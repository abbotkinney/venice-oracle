"""Bounded, append-only Semantic Relationship Registry prototype.

Triples are assertions with provenance, not proof of live capability or authority.
The three indexes are derived and rebuildable; the assertion log is canonical.
"""
from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True, order=True)
class Term:
    kind: str
    value: str
    datatype: str | None = None
    language: str | None = None

    def __post_init__(self):
        if self.kind not in ("iri", "literal") or not self.value or len(self.value) > 2048:
            raise ValueError("invalid RDF-like term")
        if self.kind == "iri" and (self.datatype is not None or self.language is not None):
            raise ValueError("IRI terms cannot carry literal metadata")
        if self.language and self.datatype:
            raise ValueError("literal cannot have both language and datatype")


@dataclass(frozen=True)
class Provenance:
    asserted_by: str
    asserted_at: int
    source_ref: str
    schema_version: str
    evidence_digest: str | None = None

    def validate(self):
        if not self.asserted_by or not self.source_ref or not self.schema_version or self.asserted_at < 0:
            raise ValueError("incomplete assertion provenance")
        if self.evidence_digest is not None:
            digest = self.evidence_digest.removeprefix("sha256:")
            if not self.evidence_digest.startswith("sha256:") or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise ValueError("evidence digest must be a full lowercase SHA-256 digest")


@dataclass(frozen=True)
class Assertion:
    assertion_id: str
    subject: Term
    predicate: Term
    object: Term
    provenance: Provenance

    def validate(self):
        if not self.assertion_id or len(self.assertion_id) > 128:
            raise ValueError("invalid assertion ID")
        if self.subject.kind != "iri" or self.predicate.kind != "iri":
            raise ValueError("subject and predicate must be IRIs")
        self.provenance.validate()


@dataclass(frozen=True)
class LifecycleEvent:
    event_id: str
    assertion_id: str
    event: str
    actor: str
    occurred_at: int
    reason: str


class RegistryError(ValueError):
    pass


class SemanticRelationshipRegistry:
    def __init__(self, max_assertions: int = 100_000, max_traversal: int = 256):
        if max_assertions < 1 or max_traversal < 1:
            raise ValueError("limits must be positive")
        self.max_assertions = max_assertions
        self.max_traversal = max_traversal
        self._assertions: list[Assertion] = []
        self._by_id: dict[str, Assertion] = {}
        self._by_subject: dict[Term, list[str]] = defaultdict(list)
        self._by_object: dict[Term, list[str]] = defaultdict(list)
        self._by_predicate: dict[Term, list[str]] = defaultdict(list)
        self._lifecycle: dict[str, str] = {}
        self._events: list[LifecycleEvent] = []

    @property
    def assertions(self) -> tuple[Assertion, ...]:
        return tuple(self._assertions)

    @property
    def events(self) -> tuple[LifecycleEvent, ...]:
        return tuple(self._events)

    def add(self, assertion: Assertion) -> None:
        assertion.validate()
        if assertion.assertion_id in self._by_id:
            raise RegistryError("duplicate assertion ID")
        if len(self._assertions) >= self.max_assertions:
            raise RegistryError("assertion capacity exceeded")
        self._assertions.append(assertion)
        self._by_id[assertion.assertion_id] = assertion
        self._by_subject[assertion.subject].append(assertion.assertion_id)
        self._by_object[assertion.object].append(assertion.assertion_id)
        self._by_predicate[assertion.predicate].append(assertion.assertion_id)
        self._lifecycle[assertion.assertion_id] = "asserted"

    def revoke(self, assertion_id: str, actor: str, occurred_at: int, reason: str) -> LifecycleEvent:
        if assertion_id not in self._by_id:
            raise RegistryError("unknown assertion")
        if self._lifecycle[assertion_id] != "asserted":
            raise RegistryError("assertion is not active")
        event = LifecycleEvent(f"evt-{len(self._events)+1}", assertion_id, "revoked",
                               actor, occurred_at, reason)
        if not actor or occurred_at < 0 or not reason:
            raise RegistryError("lifecycle event requires actor, time and reason")
        self._events.append(event)
        self._lifecycle[assertion_id] = "revoked"
        return event

    def supersede(self, assertion_id: str, replacement_id: str, actor: str,
                  occurred_at: int, reason: str) -> LifecycleEvent:
        if assertion_id not in self._by_id or replacement_id not in self._by_id:
            raise RegistryError("both assertions must exist")
        if self._lifecycle[assertion_id] != "asserted":
            raise RegistryError("assertion is not active")
        event = LifecycleEvent(f"evt-{len(self._events)+1}", assertion_id, "superseded",
                               actor, occurred_at, f"{reason}; replacement={replacement_id}")
        if not actor or occurred_at < 0 or not reason:
            raise RegistryError("lifecycle event requires actor, time and reason")
        self._events.append(event)
        self._lifecycle[assertion_id] = "superseded"
        return event

    def _select(self, ids: Iterable[str], include_inactive: bool) -> tuple[Assertion, ...]:
        return tuple(self._by_id[i] for i in ids
                     if include_inactive or self._lifecycle[i] == "asserted")

    def by_subject(self, subject: Term, include_inactive: bool = False):
        return self._select(self._by_subject.get(subject, ()), include_inactive)

    def by_object(self, object_: Term, include_inactive: bool = False):
        return self._select(self._by_object.get(object_, ()), include_inactive)

    def by_predicate(self, predicate: Term, include_inactive: bool = False):
        return self._select(self._by_predicate.get(predicate, ()), include_inactive)

    def walk(self, start: Term, max_depth: int = 3, max_nodes: int = 64) -> tuple[Term, ...]:
        if max_depth < 0 or max_nodes < 1 or max_nodes > self.max_traversal:
            raise RegistryError("traversal bound is invalid")
        seen = {start}
        queue = deque([(start, 0)])
        while queue:
            current, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for assertion in self.by_subject(current):
                nxt = assertion.object
                if nxt not in seen:
                    if len(seen) >= max_nodes:
                        raise RegistryError("traversal node budget exceeded")
                    seen.add(nxt)
                    queue.append((nxt, depth + 1))
        return tuple(sorted(seen))

    def rebuild_indexes(self) -> None:
        """Rebuild only derived indexes; never mutate the canonical assertion log."""
        self._by_subject = defaultdict(list)
        self._by_object = defaultdict(list)
        self._by_predicate = defaultdict(list)
        for assertion in self._assertions:
            self._by_subject[assertion.subject].append(assertion.assertion_id)
            self._by_object[assertion.object].append(assertion.assertion_id)
            self._by_predicate[assertion.predicate].append(assertion.assertion_id)
