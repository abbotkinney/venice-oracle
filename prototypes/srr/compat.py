"""Kernel-compatible SRR facade backed by the canonical Oracle assertion store.

This module intentionally contains no second database or independent lifecycle
model. Every lookup delegates to OracleAssertionStore and remains namespace-
scoped. A relationship is an assertion, not proof of authority or capability.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from prototypes.oracle_store.store import OracleAssertionStore
from prototypes.oracle_store.authority import AuthorityError, OracleAuthorityRegistry


class SrrCompatibilityError(ValueError):
    pass


@dataclass(frozen=True)
class SrrTerm:
    kind: str
    value: str
    datatype: str | None = None
    language: str | None = None

    def validate(self) -> None:
        if self.kind not in ("iri", "literal") or not isinstance(self.value, str):
            raise SrrCompatibilityError("term kind must be iri|literal and value must be text")
        if not self.value or len(self.value) > 2048:
            raise SrrCompatibilityError("term value must contain 1..2048 characters")
        if self.kind == "iri" and (self.datatype is not None or self.language is not None):
            raise SrrCompatibilityError("IRI terms cannot carry literal metadata")
        if self.datatype is not None and self.language is not None:
            raise SrrCompatibilityError("literal cannot carry datatype and language together")

    def to_oracle(self) -> dict[str, Any]:
        self.validate()
        value = {"term_type": self.kind, "value": self.value}
        if self.kind == "literal":
            if self.datatype is not None:
                value["datatype"] = self.datatype
            if self.language is not None:
                value["language"] = self.language
        return value

    @classmethod
    def from_oracle(cls, value: Mapping[str, Any]) -> "SrrTerm":
        return cls(value["term_type"], value["value"], value.get("datatype"), value.get("language"))

    def to_kernel_json(self) -> dict[str, Any]:
        self.validate()
        if self.kind == "iri":
            return {"Iri": self.value}
        return {"Literal": {"value": self.value, "datatype": self.datatype, "language": self.language}}


@dataclass(frozen=True)
class SrrAssertion:
    assertion_id: str
    namespace_id: str
    graph_id: str
    subject: SrrTerm
    predicate: SrrTerm
    object: SrrTerm
    asserted_by: str
    asserted_at: int
    source_ref: str
    schema_version: str = "srr/0.2"
    evidence_digest: str | None = None

    def to_oracle_envelope(self) -> dict[str, Any]:
        for term in (self.subject, self.predicate, self.object):
            term.validate()
        if self.subject.kind != "iri" or self.predicate.kind != "iri":
            raise SrrCompatibilityError("SRR subject and predicate must be IRIs")
        if not all((self.assertion_id, self.namespace_id, self.graph_id, self.asserted_by,
                    self.source_ref, self.schema_version)) or self.asserted_at < 0:
            raise SrrCompatibilityError("assertion identity, namespace, graph and provenance are required")
        stamp = datetime.fromtimestamp(self.asserted_at, timezone.utc).isoformat().replace("+00:00", "Z")
        evidence = []
        if self.evidence_digest:
            evidence.append({"digest": self.evidence_digest, "kind": "digest-reference"})
        return {
            "envelope_version": "oracle.assertion/0.1",
            "assertion_id": self.assertion_id,
            "graph": {"namespace_id": self.namespace_id, "graph_id": self.graph_id},
            "triple": {
                "subject": self.subject.to_oracle(),
                "predicate": self.predicate.to_oracle(),
                "object": self.object.to_oracle(),
            },
            "scope": {"environment": "federated", "resource_scope": [], "conditions": [], "audience": []},
            "reporter": {"principal_id": self.asserted_by, "principal_type": "node", "source_ref": self.source_ref},
            "authority": {"authority_ref": "urn:venice:authority:unverified", "delegation_ref": None},
            "evidence": evidence,
            "validity": {"asserted_at": stamp, "valid_from": stamp, "valid_until": None},
            "semantics": {"schema_version": self.schema_version, "ontology_refs": []},
            "lifecycle": {"assertion_status": "recorded", "supersedes": [], "revokes": []},
            "verification": {
                "state": "unverified", "method": None, "verified_by": None,
                "verified_at": None, "verification_evidence_refs": [],
            },
            "integrity": {"content_digest": None, "signature": None},
        }


def oracle_envelope_to_kernel_json(envelope: Mapping[str, Any], status: str = "recorded") -> dict[str, Any]:
    triple = envelope["triple"]
    def term(value):
        return SrrTerm.from_oracle(value).to_kernel_json()
    return {
        "assertion_id": envelope["assertion_id"],
        "namespace_id": envelope["graph"]["namespace_id"],
        "graph_id": envelope["graph"]["graph_id"],
        "subject": term(triple["subject"]),
        "predicate": term(triple["predicate"]),
        "object": term(triple["object"]),
        "provenance": {
            "asserted_by": envelope["reporter"]["principal_id"],
            "asserted_at": envelope["validity"]["asserted_at"],
            "source_ref": envelope["reporter"].get("source_ref", ""),
            "schema_version": envelope["semantics"]["schema_version"],
            "evidence": envelope.get("evidence", []),
        },
        "lifecycle": status,
    }


class SrrCompatibilityAdapter:
    """Stable SRR read/write facade over the single Oracle assertion store."""

    def __init__(self, store: OracleAssertionStore, *, authority: OracleAuthorityRegistry | None = None, writer: Callable[[Mapping[str, Any]], dict[str, Any]] | None = None, principal_id: str | None = None, max_query_limit: int = 100):
        if not 1 <= max_query_limit <= 100:
            raise SrrCompatibilityError("max_query_limit must be between 1 and 100")
        self.store = store
        self.authority = authority
        self.writer = writer
        self.principal_id = principal_id
        if authority is not None and authority.store is not store:
            raise SrrCompatibilityError("authority registry must share the canonical Oracle store")
        self.max_query_limit = max_query_limit

    def add(self, assertion: SrrAssertion) -> dict[str, Any]:
        if self.authority is None:
            raise SrrCompatibilityError("persistent authority registry is required for SRR writes")
        try:
            grant_id = self.authority.require(assertion.asserted_by, "assertion.append", "namespace", assertion.namespace_id)
        except AuthorityError as exc:
            raise SrrCompatibilityError(str(exc)) from exc
        if self.writer is None:
            raise SrrCompatibilityError("a node-bound assertion signer is required for SRR writes")
        envelope = assertion.to_oracle_envelope()
        envelope["authority"]["authority_ref"] = grant_id
        return self.writer(envelope)

    def _query(self, field: str, term: SrrTerm, *, namespace_id: str,
               graph_id: str | None = None, limit: int = 50,
               include_inactive: bool = False) -> tuple[dict[str, Any], ...]:
        term.validate()
        if not namespace_id:
            raise SrrCompatibilityError("namespace_id is mandatory")
        if self.authority is None or not self.principal_id:
            raise SrrCompatibilityError("persistent read authority and a reader principal are required")
        try:
            self.authority.require(self.principal_id, "assertion.read", "namespace", namespace_id)
        except AuthorityError as exc:
            raise SrrCompatibilityError(str(exc)) from exc
        if not 1 <= limit <= self.max_query_limit:
            raise SrrCompatibilityError("query limit exceeds configured bound")
        rows = self.store.find(
            **{field: term.to_oracle()}, namespace_id=namespace_id, graph_id=graph_id,
            include_statuses=None if include_inactive else ("recorded",), limit=limit,
        )
        return tuple(oracle_envelope_to_kernel_json(row, row["current_status"]) for row in rows)

    def by_subject(self, term: SrrTerm, *, namespace_id: str, graph_id: str | None = None,
                   limit: int = 50, include_inactive: bool = False):
        if term.kind != "iri":
            raise SrrCompatibilityError("subject lookup requires an IRI")
        return self._query("subject", term, namespace_id=namespace_id, graph_id=graph_id,
                           limit=limit, include_inactive=include_inactive)

    def by_object(self, term: SrrTerm, *, namespace_id: str, graph_id: str | None = None,
                  limit: int = 50, include_inactive: bool = False):
        return self._query("object", term, namespace_id=namespace_id, graph_id=graph_id,
                           limit=limit, include_inactive=include_inactive)

    def by_predicate(self, term: SrrTerm, *, namespace_id: str, graph_id: str | None = None,
                     limit: int = 50, include_inactive: bool = False):
        if term.kind != "iri":
            raise SrrCompatibilityError("predicate lookup requires an IRI")
        return self._query("predicate", term, namespace_id=namespace_id, graph_id=graph_id,
                           limit=limit, include_inactive=include_inactive)

    def revoke(self, assertion_id: str, actor: str, reason: str) -> dict[str, Any]:
        if self.authority is None:
            raise SrrCompatibilityError("persistent authority registry is required for lifecycle writes")
        record = self.store.get_assertion(assertion_id)
        namespace = record["graph"]["namespace_id"]
        try:
            grant_id = self.authority.require(actor, "assertion.revoke", "namespace", namespace)
        except AuthorityError as exc:
            raise SrrCompatibilityError(str(exc)) from exc
        result = self.store.append_lifecycle_event(
            assertion_id, "revoked", event_type="revoked", actor_ref=actor, reason=reason,
        )
        self.authority.record_event(
            "assertion.revoked", "assertion", assertion_id, actor=actor,
            actor_type="service", authority_basis="owner-issued assertion.revoke grant",
            scope="namespace:" + namespace, grant_id=grant_id, details=reason,
            evidence_value="lifecycle-event:" + assertion_id,
        )
        return result
