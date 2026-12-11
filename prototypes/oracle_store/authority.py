"""Persistent, schema-validated authority grants over the canonical Oracle SQLite store.

This module is a local policy gate, not proof of the human operator's identity.
The configured owner principal and database/configuration access are the bootstrap
trust boundary. All decisions are exact-scope and deny by default.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import FormatChecker, validate


class AuthorityError(PermissionError):
    """A local authority grant is absent, invalid, expired, or revoked."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _instant(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be text")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class OracleAuthorityRegistry:
    """Authority ledger sharing the assertion store's one SQLite database."""

    def __init__(self, store, *, owner_principal_id: str, owner_principal_type: str = "human"):
        if not isinstance(owner_principal_id, str) or not 1 <= len(owner_principal_id) <= 256:
            raise AuthorityError("a bounded local owner principal is required")
        if owner_principal_type not in {"human", "organization", "service", "agent", "platform_account"}:
            raise AuthorityError("unsupported owner principal type")
        self.store = store
        self.db = store.db
        self.owner_principal_id = owner_principal_id
        self.owner_principal_type = owner_principal_type
        root = Path(__file__).resolve().parents[2]
        self.grant_schema = json.loads((root / "schemas" / "authority-grant.schema.json").read_text(encoding="utf-8"))
        self.event_schema = json.loads((root / "schemas" / "governance-event.schema.json").read_text(encoding="utf-8"))
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS authority_grants (
          grant_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL, action TEXT NOT NULL,
          resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, issuer_id TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('active','revoked','expired')),
          not_before TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT NOT NULL,
          revoked_at TEXT, grant_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_authority_grant_match
          ON authority_grants(principal_id,action,resource_type,resource_id,status);
        CREATE TABLE IF NOT EXISTS governance_events (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
          event_type TEXT NOT NULL, subject_id TEXT NOT NULL,
          event_json TEXT NOT NULL, recorded_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS trg_governance_events_no_update
          BEFORE UPDATE ON governance_events BEGIN SELECT RAISE(ABORT,'governance events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_governance_events_no_delete
          BEFORE DELETE ON governance_events BEGIN SELECT RAISE(ABORT,'governance events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_no_delete
          BEFORE DELETE ON authority_grants BEGIN SELECT RAISE(ABORT,'authority grants are retained as historical records'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_immutable_scope
          BEFORE UPDATE ON authority_grants
          WHEN NEW.grant_id != OLD.grant_id OR NEW.principal_id != OLD.principal_id
            OR NEW.action != OLD.action OR NEW.resource_type != OLD.resource_type
            OR NEW.resource_id != OLD.resource_id OR NEW.issuer_id != OLD.issuer_id
            OR NEW.not_before != OLD.not_before OR NEW.expires_at != OLD.expires_at
            OR NEW.created_at != OLD.created_at
            OR (OLD.grant_json IS NOT NULL AND NEW.grant_json IS NOT NULL
              AND json_remove(NEW.grant_json,'$.status','$.revocation_ref') != json_remove(OLD.grant_json,'$.status','$.revocation_ref'))
          BEGIN SELECT RAISE(ABORT,'authority grant scope and issuer are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_no_reactivation
          BEFORE UPDATE ON authority_grants
          WHEN OLD.status IN ('revoked','expired') AND NEW.status != OLD.status
          BEGIN SELECT RAISE(ABORT,'revoked or expired authority grants cannot be reactivated'); END;
        """)
        self.db.commit()
        self.expire_due()

    def _record_event(self, event_type: str, subject_id: str, *, actor: str,
                      grant_id: str | None, scope: str, details: str,
                      evidence_value: str, actor_type: str | None = None,
                      authority_basis: str = "configured-local-owner-bootstrap") -> dict[str, Any]:
        occurred = _now()
        event_id = "urn:venice:oracle:event:" + uuid.uuid4().hex
        event = {
            "schema_version": "0.1",
            "event_id": event_id,
            "event_type": event_type,
            "occurred_at": occurred,
            "recorded_at": occurred,
            "subject": {"kind": "authority", "id": subject_id},
            "actor": {"principal": actor, "principal_type": actor_type or self.owner_principal_type},
            "authority": {
                "basis": authority_basis,
                "scope": scope,
                "grant_id": grant_id,
                "policy_id": None,
                "policy_version": None,
            },
            "decision_ref": None,
            "source": {"system": "venice-oracle-authority", "event_id": event_id},
            "evidence": [{
                "kind": "authority-record",
                "value": evidence_value,
                "trust": "source_reported",
            }],
            "outcome": {"state": event_type.rsplit(".", 1)[-1], "verification": "not_checked", "details": details},
            "review": {"status": "pending", "reviewer": None, "reviewed_commit": None, "evidence_ref": None},
            "deployment": {"status": "not_deployed", "environment": None, "evidence_ref": None},
            "correlation": {"command_id": None, "causation_id": None, "correlation_id": None},
        }
        validate(event, self.event_schema, format_checker=FormatChecker())
        self.db.execute(
            "INSERT INTO governance_events(event_id,event_type,subject_id,event_json,recorded_at) VALUES(?,?,?,?,?)",
            (event_id, event_type, subject_id, _canonical(event), occurred),
        )
        return event

    def grant(self, *, grant_id: str, principal_id: str, action: str,
              resource_type: str, resource_id: str, issuer_id: str,
              expires_at: str, not_before: str | None = None,
              principal_type: str = "service",
              authority_evidence: list[str] | None = None,
              evidence: list[str] | None = None) -> dict[str, Any]:
        if issuer_id != self.owner_principal_id:
            raise AuthorityError("only the configured local owner may issue grants")
        if not all(isinstance(v, str) and v for v in
                   (grant_id, principal_id, action, resource_type, resource_id, expires_at)):
            raise AuthorityError("grant identity, action, resource scope and expiry are required")
        start = not_before or _now()
        try:
            if _instant(expires_at) <= _instant(start):
                raise ValueError("expiry must follow not-before")
        except ValueError as exc:
            raise AuthorityError("grant timestamps must be timezone-aware and expiry later than start") from exc
        if not authority_evidence or not evidence:
            raise AuthorityError("issuer authority evidence and grant evidence are required")
        record = {
            "schema_version": "0.1",
            "authority_id": grant_id,
            "principal": {"id": principal_id, "type": principal_type},
            "issuer": {"principal_id": issuer_id, "authority_evidence": authority_evidence},
            "resource_scope": [{"resource_type": resource_type, "resource_id": resource_id}],
            "allowed_actions": [action],
            "denied_actions": [],
            "conditions": [],
            "validity": {"not_before": start, "expires_at": expires_at},
            "delegation": {"permitted": False, "max_depth": 0},
            "status": "active",
            "evidence": evidence,
            "revocation_ref": None,
        }
        try:
            validate(record, self.grant_schema, format_checker=FormatChecker())
        except Exception as exc:
            raise AuthorityError("authority grant failed JSON Schema validation") from exc
        with self.db:
            self.db.execute(
                """INSERT INTO authority_grants
                (grant_id,principal_id,action,resource_type,resource_id,issuer_id,status,
                 not_before,expires_at,created_at,revoked_at,grant_json)
                VALUES(?,?,?,?,?,?,?,?,?,?,NULL,?)""",
                (grant_id, principal_id, action, resource_type, resource_id, issuer_id,
                 "active", start, expires_at, _now(), _canonical(record)),
            )
            self._record_event(
                "authority.granted", grant_id, actor=issuer_id, grant_id=grant_id,
                scope=resource_type + ":" + resource_id, details="Local owner issued an exact-scope grant.",
                evidence_value="; ".join(evidence),
            )
        return record

    def revoke(self, grant_id: str, *, issuer_id: str, reason: str) -> dict[str, Any]:
        if issuer_id != self.owner_principal_id:
            raise AuthorityError("only the configured local owner may revoke grants")
        if not isinstance(reason, str) or not 1 <= len(reason) <= 1024:
            raise AuthorityError("a bounded revocation reason is required")
        row = self.db.execute(
            "SELECT grant_json,status,resource_type,resource_id FROM authority_grants WHERE grant_id=? AND issuer_id=?",
            (grant_id, issuer_id),
        ).fetchone()
        if row is None or row["status"] != "active":
            raise AuthorityError("active grant from this local owner was not found")
        record = json.loads(row["grant_json"])
        record["status"] = "revoked"
        record["revocation_ref"] = "urn:venice:oracle:revocation:" + uuid.uuid4().hex
        with self.db:
            self.db.execute(
                "UPDATE authority_grants SET status='revoked',revoked_at=?,grant_json=? WHERE grant_id=?",
                (_now(), _canonical(record), grant_id),
            )
            self._record_event(
                "authority.revoked", grant_id, actor=issuer_id, grant_id=grant_id,
                scope=row["resource_type"] + ":" + row["resource_id"],
                details=reason, evidence_value=record["revocation_ref"],
            )
        return record

    def expire_due(self, *, now: str | None = None) -> int:
        instant = _instant(now or _now())
        rows = self.db.execute(
            "SELECT grant_id,grant_json,resource_type,resource_id,issuer_id FROM authority_grants WHERE status='active'"
        ).fetchall()
        expired = 0
        for row in rows:
            try:
                if _instant(json.loads(row["grant_json"])["validity"]["expires_at"]) > instant:
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            record = json.loads(row["grant_json"])
            record["status"] = "expired"
            with self.db:
                self.db.execute(
                    "UPDATE authority_grants SET status='expired',grant_json=? WHERE grant_id=? AND status='active'",
                    (_canonical(record), row["grant_id"]),
                )
                self._record_event(
                    "authority.expired", row["grant_id"], actor="local-authority-runtime",
                    actor_type="service", grant_id=row["grant_id"],
                    scope=row["resource_type"] + ":" + row["resource_id"],
                    details="Grant expired at its declared validity boundary.",
                    evidence_value=row["grant_id"],
                    authority_basis="persisted-grant-validity",
                )
            expired += 1
        return expired

    def matching_grant(self, principal_id: str, action: str, resource_type: str,
                       resource_id: str, *, now: str | None = None) -> dict[str, Any] | None:
        instant = _instant(now or _now())
        rows = self.db.execute(
            """SELECT grant_json FROM authority_grants
               WHERE principal_id=? AND action=? AND resource_type=? AND resource_id=? AND status='active'""",
            (principal_id, action, resource_type, resource_id),
        ).fetchall()
        for row in rows:
            record = json.loads(row["grant_json"])
            if record.get("status") != "active" or action in record.get("denied_actions", []):
                continue
            validity = record["validity"]
            try:
                if _instant(validity["not_before"]) <= instant < _instant(validity["expires_at"]):
                    return record
            except (KeyError, ValueError, TypeError):
                continue
        return None

    def authorize(self, principal_id: str, action: str, resource_type: str,
                  resource_id: str, *, now: str | None = None) -> bool:
        return self.matching_grant(principal_id, action, resource_type, resource_id, now=now) is not None

    def require(self, principal_id: str, action: str, resource_type: str,
                resource_id: str, *, now: str | None = None) -> str:
        record = self.matching_grant(principal_id, action, resource_type, resource_id, now=now)
        if record is None:
            raise AuthorityError("authority denied: " + action + " on " + resource_type + ":" + resource_id)
        return record["authority_id"]

    def record_event(self, event_type: str, subject_kind: str, subject_id: str, *,
                     actor: str, actor_type: str = "service", authority_basis: str,
                     scope: str, grant_id: str | None = None,
                     details: str, evidence_value: str) -> dict[str, Any]:
        allowed = {
            "peer.registered", "peer.approved", "peer.revoked",
            "federation.created", "federation.membership_changed",
            "assertion.appended", "assertion.replicated", "assertion.revoked", "federation.bundle.exported", "federation.bundle.imported",
        }
        if event_type not in allowed:
            raise AuthorityError("unsupported governance event type")
        if not all(isinstance(v, str) and v for v in (subject_kind, subject_id, actor, authority_basis, scope, details, evidence_value)):
            raise AuthorityError("governance event fields must be non-empty strings")
        occurred = _now()
        event_id = "urn:venice:oracle:event:" + uuid.uuid4().hex
        event = {
            "schema_version": "0.1", "event_id": event_id, "event_type": event_type,
            "occurred_at": occurred, "recorded_at": occurred,
            "subject": {"kind": subject_kind, "id": subject_id},
            "actor": {"principal": actor, "principal_type": actor_type},
            "authority": {"basis": authority_basis, "scope": scope, "grant_id": grant_id,
                          "policy_id": None, "policy_version": None},
            "decision_ref": None,
            "source": {"system": "venice-oracle-runtime", "event_id": event_id},
            "evidence": [{"kind": "runtime-event", "value": evidence_value, "trust": "source_reported"}],
            "outcome": {"state": event_type.rsplit(".", 1)[-1], "verification": "not_checked", "details": details},
            "review": {"status": "pending", "reviewer": None, "reviewed_commit": None, "evidence_ref": None},
            "deployment": {"status": "not_deployed", "environment": None, "evidence_ref": None},
            "correlation": {"command_id": None, "causation_id": None, "correlation_id": None},
        }
        validate(event, self.event_schema, format_checker=FormatChecker())
        with self.db:
            self.db.execute(
                "INSERT INTO governance_events(event_id,event_type,subject_id,event_json,recorded_at) VALUES(?,?,?,?,?)",
                (event_id, event_type, subject_id, _canonical(event), occurred),
            )
        return event

    def verify_historical_grant(self, grant_id: str, principal_id: str,
                                actions: set[str], resource_type: str,
                                resource_id: str, occurred_at: str) -> bool:
        """Verify that a retained grant authorized an event at its recorded time."""
        row = self.db.execute(
            "SELECT principal_id,action,resource_type,resource_id,not_before,expires_at,status,revoked_at,grant_json FROM authority_grants WHERE grant_id=?",
            (grant_id,),
        ).fetchone()
        if row is None:
            return False
        if (
            row["principal_id"] != principal_id or row["action"] not in actions
            or row["resource_type"] != resource_type or row["resource_id"] != resource_id
        ):
            return False
        try:
            record = json.loads(row["grant_json"])
            validate(record, self.grant_schema, format_checker=FormatChecker())
            event_time = _instant(occurred_at)
            if record.get("principal", {}).get("id") != principal_id:
                return False
            if row["action"] not in record.get("allowed_actions", []):
                return False
            if not any(
                scope.get("resource_type") == resource_type and scope.get("resource_id") == resource_id
                for scope in record.get("resource_scope", [])
            ):
                return False
            if not (_instant(row["not_before"]) <= event_time < _instant(row["expires_at"])):
                return False
            if row["status"] == "revoked" and row["revoked_at"] and event_time >= _instant(row["revoked_at"]):
                return False
            return True
        except (ValueError, TypeError, KeyError):
            return False

    def list_grants(self) -> list[dict[str, Any]]:
        rows = self.db.execute("SELECT grant_json FROM authority_grants ORDER BY created_at,grant_id").fetchall()
        return [json.loads(row["grant_json"]) for row in rows]

    def recent_events(self, limit: int = 50) -> list[dict[str, Any]]:
        if not 1 <= limit <= 200:
            raise AuthorityError("event limit must be between 1 and 200")
        rows = self.db.execute(
            "SELECT event_json FROM governance_events ORDER BY seq DESC LIMIT ?", (limit,)
        ).fetchall()
        return [json.loads(row["event_json"]) for row in rows]
