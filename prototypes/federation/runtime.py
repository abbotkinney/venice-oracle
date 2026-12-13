"""Scoped, signed, transport-neutral Oracle federation runtime (prototype).

Trust is explicit and pinned: peer descriptors are checked against configured
Ed25519 public keys. A federation agreement grants only namespace-scoped
assertion publication and, separately, lifecycle revocation. It never grants
execution, resource access, radio transmit, or Phonecian leases.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from jsonschema import FormatChecker, validate

from prototypes.oracle_store.store import OracleAssertionStore, STATUSES
from prototypes.oracle_store.authority import AuthorityError, OracleAuthorityRegistry


PROTOCOL_VERSION = "oracle-federation/0.1"
MAX_CLOCK_SKEW_SECONDS = 300
CHALLENGE_TTL_SECONDS = 60
MAX_PENDING_CHALLENGES_GLOBAL = 1024
MAX_PENDING_INBOUND_PER_PEER = 8
MAX_PENDING_OUTBOUND_PER_PEER = 4
_MESSAGE_SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "federation-message-0.1.schema.json"
with _MESSAGE_SCHEMA_PATH.open("r", encoding="utf-8") as _schema_file:
    _MESSAGE_SCHEMA = json.load(_schema_file)
TERMINAL_STATUSES = {"superseded", "revoked", "expired", "rejected"}


class FederationError(ValueError):
    """A federation message failed identity, freshness, scope, or schema checks."""


def _validate_message(message: Mapping[str, Any]) -> None:
    try:
        validate(message, _MESSAGE_SCHEMA, format_checker=FormatChecker())
    except Exception as exc:
        raise FederationError("federation message failed JSON Schema validation") from exc


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise FederationError("invalid base64 field")
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except Exception as exc:
        raise FederationError("invalid base64 field") from exc


def public_key_b64(key: Ed25519PublicKey) -> str:
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return _b64encode(raw)


def _public_key(value: str) -> Ed25519PublicKey:
    raw = _b64decode(value)
    if len(raw) != 32:
        raise FederationError("Ed25519 public key must be 32 bytes")
    return Ed25519PublicKey.from_public_bytes(raw)


def _without_signature(message: Mapping[str, Any]) -> dict[str, Any]:
    value = dict(message)
    value.pop("signature", None)
    return value


def _sign(private_key: Ed25519PrivateKey, message: Mapping[str, Any]) -> dict[str, Any]:
    body = _without_signature(message)
    body["signature"] = _b64encode(private_key.sign(canonical_json(body)))
    return body


def _verify(public_key: Ed25519PublicKey, message: Mapping[str, Any]) -> None:
    signature = _b64decode(message.get("signature", ""))
    try:
        public_key.verify(signature, canonical_json(_without_signature(message)))
    except InvalidSignature as exc:
        raise FederationError("signature verification failed") from exc


class FederationNode:
    """Federation endpoint bound to one canonical OracleAssertionStore."""

    def __init__(
        self,
        store: OracleAssertionStore,
        *,
        peer_id: str,
        key_id: str,
        private_key: Ed25519PrivateKey,
        owned_namespaces: tuple[str, ...] | list[str],
        trusted_peers: Mapping[str, Mapping[str, Any]],
        authority: OracleAuthorityRegistry | None = None,
        clock: Callable[[], float] = time.time,
        max_batch: int = 100,
        max_clock_skew: int = MAX_CLOCK_SKEW_SECONDS,
    ):
        if not isinstance(peer_id, str) or not 1 <= len(peer_id) <= 256 or not isinstance(key_id, str) or not 1 <= len(key_id) <= 128:
            raise FederationError("peer_id and key_id must be bounded non-empty strings")
        if not isinstance(private_key, Ed25519PrivateKey):
            raise FederationError("private_key must be an Ed25519 private key")
        if isinstance(owned_namespaces, str) or not isinstance(owned_namespaces, (tuple, list, set, frozenset)):
            raise FederationError("owned_namespaces must be a collection of namespace identifiers")
        if not 1 <= max_batch <= 100:
            raise FederationError("max_batch must be between 1 and 100")
        if not 1 <= max_clock_skew <= 3600:
            raise FederationError("max_clock_skew must be between 1 and 3600 seconds")
        if not isinstance(authority, OracleAuthorityRegistry) or authority.store is not store:
            raise FederationError("a persistent authority registry sharing the canonical store is required")
        self.store = store
        self.authority = authority
        self.peer_id = peer_id
        self.key_id = key_id
        self.private_key = private_key
        self.owned_namespaces = frozenset(owned_namespaces)
        if not self.owned_namespaces or any(not isinstance(x, str) or not x or len(x) > 512 for x in self.owned_namespaces):
            raise FederationError("owned namespaces must be non-empty bounded strings")
        if isinstance(trusted_peers, (str, bytes)) or not isinstance(trusted_peers, Mapping):
            raise FederationError("trusted_peers must be a mapping of pinned peer configurations")
        self.clock = clock
        self.max_batch = max_batch
        self.max_clock_skew = max_clock_skew
        self.trusted_peers: dict[str, dict[str, Any]] = {}
        for remote_id, config in trusted_peers.items():
            if not isinstance(remote_id, str) or not remote_id or not isinstance(config, Mapping):
                raise FederationError("trusted peer entries require a peer ID and configuration object")
            if remote_id == peer_id:
                raise FederationError("a node cannot trust itself as a remote peer")
            pub = config.get("public_key")
            kid = config.get("key_id")
            if (not isinstance(pub, str) or not pub or not isinstance(kid, str)
                    or not 1 <= len(kid) <= 128 or len(remote_id) > 256):
                raise FederationError(f"trusted peer {remote_id} requires bounded pinned key_id and public_key")
            _public_key(pub)
            if "revoked" in config and type(config["revoked"]) is not bool:
                raise FederationError("trusted peer revoked flag must be boolean")
            raw_namespaces = config.get("namespaces", ())
            raw_revoke_namespaces = config.get("revoke_namespaces", ())
            if (isinstance(raw_namespaces, str) or not isinstance(raw_namespaces, (tuple, list, set, frozenset))
                    or isinstance(raw_revoke_namespaces, str)
                    or not isinstance(raw_revoke_namespaces, (tuple, list, set, frozenset))):
                raise FederationError("peer namespace grants must be explicit collections")
            namespaces = frozenset(raw_namespaces)
            revoke_namespaces = frozenset(raw_revoke_namespaces)
            if any(not isinstance(x, str) or not x or len(x) > 512 for x in namespaces | revoke_namespaces):
                raise FederationError("peer namespace grants must be non-empty bounded strings")
            if not revoke_namespaces.issubset(namespaces):
                raise FederationError("revoke_namespaces must be a subset of namespaces")
            self.trusted_peers[remote_id] = {
                "key_id": kid, "public_key": pub, "namespaces": namespaces,
                "revoke_namespaces": revoke_namespaces, "revoked": bool(config.get("revoked", False)),
            }
        self._schema()

    def _schema(self) -> None:
        self.store.db.executescript("""
        CREATE TABLE IF NOT EXISTS federation_challenges (
          peer_id TEXT NOT NULL, nonce TEXT NOT NULL,
          direction TEXT NOT NULL CHECK(direction IN ('inbound','outbound')),
          created_at INTEGER NOT NULL, consumed INTEGER NOT NULL DEFAULT 0 CHECK(consumed IN (0,1)),
          PRIMARY KEY(peer_id,nonce,direction)
        );
        CREATE TABLE IF NOT EXISTS federation_inbox (
          peer_id TEXT NOT NULL, nonce TEXT NOT NULL, bundle_digest TEXT NOT NULL,
          received_at INTEGER NOT NULL, PRIMARY KEY(peer_id,nonce)
        );
        CREATE TABLE IF NOT EXISTS federation_imports (
          peer_id TEXT NOT NULL, assertion_id TEXT NOT NULL, content_digest TEXT NOT NULL,
          received_at INTEGER NOT NULL, PRIMARY KEY(peer_id,assertion_id)
        );
        CREATE TABLE IF NOT EXISTS federation_conflicts (
          conflict_id INTEGER PRIMARY KEY AUTOINCREMENT, peer_id TEXT NOT NULL,
          assertion_id TEXT NOT NULL, local_digest TEXT NOT NULL, remote_digest TEXT NOT NULL,
          observed_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS federation_peer_state (
          peer_id TEXT PRIMARY KEY, last_success_at INTEGER NOT NULL,
          protocol_version TEXT NOT NULL, last_bundle_digest TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS trg_federation_inbox_no_update
          BEFORE UPDATE ON federation_inbox BEGIN SELECT RAISE(ABORT,'federation inbox receipts are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_inbox_no_delete
          BEFORE DELETE ON federation_inbox BEGIN SELECT RAISE(ABORT,'federation inbox receipts are retained'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_imports_no_update
          BEFORE UPDATE ON federation_imports BEGIN SELECT RAISE(ABORT,'federation import receipts are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_imports_no_delete
          BEFORE DELETE ON federation_imports BEGIN SELECT RAISE(ABORT,'federation import receipts are retained'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_conflicts_no_update
          BEFORE UPDATE ON federation_conflicts BEGIN SELECT RAISE(ABORT,'federation conflicts are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_conflicts_no_delete
          BEFORE DELETE ON federation_conflicts BEGIN SELECT RAISE(ABORT,'federation conflicts are retained'); END;
        CREATE TABLE IF NOT EXISTS federation_peer_pins (
          peer_id TEXT PRIMARY KEY, key_id TEXT NOT NULL, public_key TEXT NOT NULL,
          namespaces_json TEXT NOT NULL, revoke_namespaces_json TEXT NOT NULL,
          revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)),
          pinned_at INTEGER NOT NULL, revoked_at INTEGER, revocation_actor TEXT, revocation_reason TEXT
        );
        CREATE TABLE IF NOT EXISTS federation_peer_events (
          event_id INTEGER PRIMARY KEY AUTOINCREMENT, peer_id TEXT NOT NULL,
          event_type TEXT NOT NULL, key_id TEXT NOT NULL, actor_ref TEXT NOT NULL,
          reason TEXT NOT NULL, occurred_at INTEGER NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS trg_federation_peer_events_no_update
          BEFORE UPDATE ON federation_peer_events BEGIN SELECT RAISE(ABORT,'federation peer events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federation_peer_events_no_delete
          BEFORE DELETE ON federation_peer_events BEGIN SELECT RAISE(ABORT,'federation peer events are append-only'); END;
        CREATE TABLE IF NOT EXISTS federation_local_identity (
          singleton INTEGER PRIMARY KEY CHECK(singleton=1), peer_id TEXT NOT NULL,
          key_id TEXT NOT NULL, public_key TEXT NOT NULL, pinned_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS federations (
          federation_id TEXT PRIMARY KEY, label TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('active','suspended','closed')),
          created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS federation_agreements (
          agreement_id TEXT PRIMARY KEY, federation_id TEXT NOT NULL REFERENCES federations(federation_id),
          local_peer_id TEXT NOT NULL, remote_peer_id TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('active','suspended','revoked')),
          namespaces_json TEXT NOT NULL, revoke_namespaces_json TEXT NOT NULL,
          approved_by TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
          UNIQUE(local_peer_id,remote_peer_id)
        );
        CREATE TABLE IF NOT EXISTS federation_memberships (
          federation_id TEXT NOT NULL REFERENCES federations(federation_id),
          peer_id TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','active','revoked')),
          agreement_id TEXT NOT NULL REFERENCES federation_agreements(agreement_id),
          joined_at INTEGER NOT NULL, PRIMARY KEY(federation_id,peer_id)
        );
        CREATE TRIGGER IF NOT EXISTS trg_local_identity_no_update
          BEFORE UPDATE ON federation_local_identity BEGIN SELECT RAISE(ABORT,'local peer identity pin is immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_local_identity_no_delete
          BEFORE DELETE ON federation_local_identity BEGIN SELECT RAISE(ABORT,'local peer identity pin is retained'); END;
        CREATE TRIGGER IF NOT EXISTS trg_peer_pins_immutable
          BEFORE UPDATE ON federation_peer_pins
          WHEN NEW.key_id != OLD.key_id OR NEW.public_key != OLD.public_key
            OR NEW.namespaces_json != OLD.namespaces_json
            OR NEW.revoke_namespaces_json != OLD.revoke_namespaces_json
            OR NEW.pinned_at != OLD.pinned_at
            OR (OLD.revoked=1 AND (NEW.revoked=0 OR NEW.revoked_at != OLD.revoked_at
              OR NEW.revocation_actor != OLD.revocation_actor OR NEW.revocation_reason != OLD.revocation_reason))
          BEGIN SELECT RAISE(ABORT,'peer identity and scope pins are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_peer_pins_no_delete
          BEFORE DELETE ON federation_peer_pins BEGIN SELECT RAISE(ABORT,'peer pins are retained'); END;
        CREATE TRIGGER IF NOT EXISTS trg_agreements_immutable_scope
          BEFORE UPDATE ON federation_agreements
          WHEN NEW.agreement_id != OLD.agreement_id OR NEW.federation_id != OLD.federation_id
            OR NEW.local_peer_id != OLD.local_peer_id OR NEW.remote_peer_id != OLD.remote_peer_id
            OR NEW.namespaces_json != OLD.namespaces_json
            OR NEW.revoke_namespaces_json != OLD.revoke_namespaces_json
            OR NEW.approved_by != OLD.approved_by OR NEW.created_at != OLD.created_at
          BEGIN SELECT RAISE(ABORT,'federation agreement identity and scope are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_agreements_no_reactivation
          BEFORE UPDATE ON federation_agreements
          WHEN OLD.status IN ('suspended','revoked') AND NEW.status='active'
          BEGIN SELECT RAISE(ABORT,'suspended or revoked agreements cannot be reactivated'); END;
        CREATE TRIGGER IF NOT EXISTS trg_memberships_immutable_identity
          BEFORE UPDATE ON federation_memberships
          WHEN NEW.federation_id != OLD.federation_id OR NEW.peer_id != OLD.peer_id
            OR NEW.agreement_id != OLD.agreement_id OR NEW.joined_at != OLD.joined_at
          BEGIN SELECT RAISE(ABORT,'federation membership identity is immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_memberships_no_reactivation
          BEFORE UPDATE ON federation_memberships
          WHEN (OLD.status='revoked' AND NEW.status!='revoked')
            OR (OLD.status='active' AND NEW.status='pending')
          BEGIN SELECT RAISE(ABORT,'revoked federation membership cannot be reactivated'); END;
        CREATE TRIGGER IF NOT EXISTS trg_memberships_no_delete
          BEFORE DELETE ON federation_memberships BEGIN SELECT RAISE(ABORT,'federation memberships are retained'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federations_immutable_identity
          BEFORE UPDATE ON federations
          WHEN NEW.federation_id != OLD.federation_id OR NEW.label != OLD.label OR NEW.created_at != OLD.created_at
          BEGIN SELECT RAISE(ABORT,'federation identity is immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federations_no_reactivation
          BEFORE UPDATE ON federations
          WHEN OLD.status IN ('suspended','closed') AND NEW.status='active'
          BEGIN SELECT RAISE(ABORT,'suspended or closed federation cannot be reactivated'); END;
        CREATE TRIGGER IF NOT EXISTS trg_federations_no_delete
          BEFORE DELETE ON federations BEGIN SELECT RAISE(ABORT,'federation records are retained'); END;
        """)
        self._pin_local_identity()
        self._load_or_pin_peers()

    def _pin_local_identity(self) -> None:
        public = public_key_b64(self.private_key.public_key())
        row = self.store.db.execute("SELECT peer_id,key_id,public_key FROM federation_local_identity WHERE singleton=1").fetchone()
        if row is None:
            with self.store.db:
                self.store.db.execute(
                    "INSERT INTO federation_local_identity(singleton,peer_id,key_id,public_key,pinned_at) VALUES(1,?,?,?,?)",
                    (self.peer_id, self.key_id, public, int(self.clock())),
                )
            return
        if row["peer_id"] != self.peer_id or row["key_id"] != self.key_id or row["public_key"] != public:
            raise FederationError("local peer identity/key differs from the durable local identity pin; key rotation requires an explicit reviewed workflow")

    def _pair_federation_id(self, remote_peer_id: str) -> str:
        pair = "\\0".join(sorted((self.peer_id, remote_peer_id)))
        return "urn:venice:federation:pair:" + hashlib.sha256(pair.encode("utf-8")).hexdigest()

    def _persist_agreement(self, remote_peer_id: str, config: Mapping[str, Any]) -> None:
        now = int(self.clock())
        federation_id = self._pair_federation_id(remote_peer_id)
        agreement_id = "urn:venice:federation:agreement:" + hashlib.sha256(
            (self.peer_id + "\\0" + remote_peer_id).encode("utf-8")
        ).hexdigest()
        namespaces_json = canonical_json(sorted(config["namespaces"])).decode("utf-8")
        revoke_json = canonical_json(sorted(config["revoke_namespaces"])).decode("utf-8")
        status = "revoked" if config["revoked"] else "active"
        with self.store.db:
            self.store.db.execute(
                "INSERT OR IGNORE INTO federations(federation_id,label,status,created_at) VALUES(?,?,?,?)",
                (federation_id, "Bilateral Oracle federation " + self.peer_id + " ↔ " + remote_peer_id,
                 "suspended" if status == "revoked" else "active", now),
            )
            row = self.store.db.execute(
                "SELECT * FROM federation_agreements WHERE local_peer_id=? AND remote_peer_id=?",
                (self.peer_id, remote_peer_id),
            ).fetchone()
            if row is None:
                self.store.db.execute(
                    """INSERT INTO federation_agreements
                    (agreement_id,federation_id,local_peer_id,remote_peer_id,status,namespaces_json,
                     revoke_namespaces_json,approved_by,created_at,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (agreement_id,federation_id,self.peer_id,remote_peer_id,status,namespaces_json,
                     revoke_json,"local-operator-config",now,now),
                )
                self.store.db.execute(
                    "INSERT OR IGNORE INTO federation_memberships(federation_id,peer_id,status,agreement_id,joined_at) VALUES(?,?,?,?,?)",
                    (federation_id,self.peer_id,"active",agreement_id,now),
                )
                self.store.db.execute(
                    "INSERT OR IGNORE INTO federation_memberships(federation_id,peer_id,status,agreement_id,joined_at) VALUES(?,?,?,?,?)",
                    (federation_id,remote_peer_id,status,agreement_id,now),
                )
                self.authority.record_event(
                    "federation.created","federation",federation_id,actor="local-operator-config",
                    actor_type="service",authority_basis="out-of-band-local-operator-configuration",
                    scope="federation:"+federation_id,details="Bilateral peer agreement persisted.",
                    evidence_value=agreement_id,
                )
                if status == "active":
                    self.authority.record_event(
                        "peer.approved","peer",remote_peer_id,actor="local-operator-config",
                        actor_type="service",authority_basis="out-of-band-local-operator-configuration",
                        scope="peer:"+remote_peer_id,details="Remote peer key and namespace scope pinned.",
                        evidence_value=agreement_id,
                    )
                else:
                    self.authority.record_event(
                        "peer.revoked","peer",remote_peer_id,actor="local-operator-config",
                        actor_type="service",authority_basis="out-of-band-local-operator-configuration",
                        scope="peer:"+remote_peer_id,details="Peer was configured revoked at initial pin.",
                        evidence_value=agreement_id,
                    )
                self.authority.record_event(
                    "federation.membership_changed","peer",remote_peer_id,actor="local-operator-config",
                    actor_type="service",authority_basis="out-of-band-local-operator-configuration",
                    scope="federation:"+federation_id,
                    details="Peer admitted to bilateral federation." if status == "active" else "Peer membership initialized as revoked.",
                    evidence_value=agreement_id,
                )
            else:
                if (row["agreement_id"] != agreement_id or row["federation_id"] != federation_id
                        or row["namespaces_json"] != namespaces_json
                        or row["revoke_namespaces_json"] != revoke_json):
                    raise FederationError("persisted federation agreement differs from local operator configuration")
                if status == "revoked" and row["status"] != "revoked":
                    self.store.db.execute(
                        "UPDATE federation_agreements SET status='revoked',updated_at=? WHERE agreement_id=?",
                        (now,agreement_id),
                    )
                    self.store.db.execute(
                        "UPDATE federation_memberships SET status='revoked' WHERE federation_id=? AND peer_id=?",
                        (federation_id,remote_peer_id),
                    )
                    self.store.db.execute(
                        "UPDATE federations SET status='suspended' WHERE federation_id=?",
                        (federation_id,),
                    )

    def _load_or_pin_peers(self) -> None:
        """Persist operator-pinned peer identities and immutable scope agreements.

        Existing pins are never silently replaced by constructor configuration.
        Revocation is sticky; restoring trust or rotating a key requires a
        separately reviewed explicit workflow.
        """
        now = int(self.clock())
        for peer_id, config in self.trusted_peers.items():
            namespaces = sorted(config["namespaces"])
            revoke_namespaces = sorted(config["revoke_namespaces"])
            namespaces_json = canonical_json(namespaces).decode("utf-8")
            revoke_json = canonical_json(revoke_namespaces).decode("utf-8")
            row = self.store.db.execute(
                "SELECT * FROM federation_peer_pins WHERE peer_id=?", (peer_id,)
            ).fetchone()
            if row is None:
                with self.store.db:
                    self.store.db.execute(
                        "INSERT INTO federation_peer_pins(peer_id,key_id,public_key,namespaces_json,revoke_namespaces_json,revoked,pinned_at) VALUES(?,?,?,?,?,?,?)",
                        (peer_id, config["key_id"], config["public_key"], namespaces_json,
                         revoke_json, int(config["revoked"]), now),
                    )
                    self.store.db.execute(
                        "INSERT INTO federation_peer_events(peer_id,event_type,key_id,actor_ref,reason,occurred_at) VALUES(?,?,?,?,?,?)",
                        (peer_id, "pinned", config["key_id"], "local-operator-config",
                         "initial out-of-band peer pin and namespace agreement", now),
                    )
                    if config["revoked"]:
                        self.store.db.execute(
                            "INSERT INTO federation_peer_events(peer_id,event_type,key_id,actor_ref,reason,occurred_at) VALUES(?,?,?,?,?,?)",
                            (peer_id, "revoked", config["key_id"], "local-operator-config",
                             "peer configured revoked at initial pin", now),
                        )
                self._persist_agreement(peer_id, config)
                continue
            if (row["key_id"] != config["key_id"] or row["public_key"] != config["public_key"]
                    or row["namespaces_json"] != namespaces_json
                    or row["revoke_namespaces_json"] != revoke_json):
                raise FederationError(
                    f"persisted trust pin or namespace agreement for {peer_id} differs; "
                    "key rotation and grant changes require an explicit reviewed workflow"
                )
            if config["revoked"] and not row["revoked"]:
                self.revoke_peer(peer_id, actor_ref=self.authority.owner_principal_id,
                                 reason="operator configuration revoked peer")
                row = self.store.db.execute(
                    "SELECT * FROM federation_peer_pins WHERE peer_id=?", (peer_id,)
                ).fetchone()
            config["revoked"] = bool(row["revoked"])
            self._persist_agreement(peer_id, config)

    def revoke_peer(self, remote_peer_id: str, *, actor_ref: str, reason: str) -> dict[str, Any]:
        """Durably revoke a pinned peer; there is intentionally no implicit reactivation."""
        if not isinstance(actor_ref, str) or not 1 <= len(actor_ref) <= 256:
            raise FederationError("peer revocation requires a bounded actor reference")
        if not isinstance(reason, str) or not 1 <= len(reason) <= 1024:
            raise FederationError("peer revocation requires a bounded reason")
        row = self.store.db.execute(
            "SELECT key_id,revoked FROM federation_peer_pins WHERE peer_id=?", (remote_peer_id,)
        ).fetchone()
        if row is None:
            raise FederationError("cannot revoke an unknown peer")
        if row["revoked"]:
            self.trusted_peers[remote_peer_id]["revoked"] = True
            return {"peer_id": remote_peer_id, "revoked": True, "changed": False}
        try:
            grant_id = self.authority.require(actor_ref, "peer.revoke", "peer", remote_peer_id)
        except AuthorityError as exc:
            raise FederationError(str(exc)) from exc
        now = int(self.clock())
        with self.store.db:
            self.store.db.execute(
                "UPDATE federation_peer_pins SET revoked=1,revoked_at=?,revocation_actor=?,revocation_reason=? WHERE peer_id=? AND revoked=0",
                (now, actor_ref, reason, remote_peer_id),
            )
            self.store.db.execute(
                "INSERT INTO federation_peer_events(peer_id,event_type,key_id,actor_ref,reason,occurred_at) VALUES(?,?,?,?,?,?)",
                (remote_peer_id, "revoked", row["key_id"], actor_ref, reason, now),
            )
            agreement = self.store.db.execute(
                "SELECT agreement_id,federation_id FROM federation_agreements WHERE local_peer_id=? AND remote_peer_id=?",
                (self.peer_id, remote_peer_id),
            ).fetchone()
            if agreement:
                self.store.db.execute("UPDATE federation_agreements SET status='revoked',updated_at=? WHERE agreement_id=?",(now,agreement["agreement_id"]))
                self.store.db.execute("UPDATE federation_memberships SET status='revoked' WHERE federation_id=? AND peer_id=?",(agreement["federation_id"],remote_peer_id))
                self.store.db.execute("UPDATE federations SET status='suspended' WHERE federation_id=?",(agreement["federation_id"],))
            self.authority.record_event(
                "peer.revoked","peer",remote_peer_id,actor=actor_ref,
                actor_type=self.authority.owner_principal_type,
                authority_basis="owner-issued peer.revoke grant",
                scope="peer:"+remote_peer_id,grant_id=grant_id,details=reason,evidence_value=agreement["agreement_id"] if agreement else remote_peer_id,
            )
            if agreement:
                self.authority.record_event(
                    "federation.membership_changed","peer",remote_peer_id,actor=actor_ref,
                    actor_type=self.authority.owner_principal_type,
                    authority_basis="owner-issued peer.revoke grant",
                    scope="federation:"+agreement["federation_id"],grant_id=grant_id,
                    details="Peer membership revoked.",evidence_value=agreement["agreement_id"],
                )
        self.trusted_peers[remote_peer_id]["revoked"] = True
        return {"peer_id": remote_peer_id, "revoked": True, "changed": True}

    def peer_pin_history(self, remote_peer_id: str) -> list[dict[str, Any]]:
        rows = self.store.db.execute(
            "SELECT event_id,event_type,key_id,actor_ref,reason,occurred_at FROM federation_peer_events WHERE peer_id=? ORDER BY event_id",
            (remote_peer_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def descriptor(self) -> dict[str, Any]:
        public = public_key_b64(self.private_key.public_key())
        body = {
            "descriptor_version": "oracle-peer/0.1",
            "peer_id": self.peer_id,
            "key_id": self.key_id,
            "public_key": public,
            "namespaces": sorted(self.owned_namespaces),
            "protocol_versions": [PROTOCOL_VERSION],
            "created_at": int(self.clock()),
        }
        return _sign(self.private_key, body)

    def _trusted_descriptor(self, descriptor: Mapping[str, Any]) -> tuple[str, dict[str, Any], Ed25519PublicKey]:
        if not isinstance(descriptor, Mapping):
            raise FederationError("peer descriptor must be an object")
        peer_id = descriptor.get("peer_id")
        if not isinstance(peer_id, str) or not peer_id:
            raise FederationError("peer descriptor requires a peer_id")
        config = self.trusted_peers.get(peer_id)
        if not config or config["revoked"]:
            raise FederationError("unknown or revoked peer")
        if descriptor.get("descriptor_version") != "oracle-peer/0.1":
            raise FederationError("unsupported peer descriptor version")
        if descriptor.get("key_id") != config["key_id"] or descriptor.get("public_key") != config["public_key"]:
            raise FederationError("peer key does not match the locally pinned identity")
        key = _public_key(config["public_key"])
        _verify(key, descriptor)
        created_at = descriptor.get("created_at")
        if type(created_at) is not int or abs(int(self.clock()) - created_at) > self.max_clock_skew:
            raise FederationError("stale peer descriptor")
        namespaces = descriptor.get("namespaces")
        if (not isinstance(namespaces, list) or len(namespaces) > 256
                or any(not isinstance(x, str) or not 1 <= len(x) <= 512 for x in namespaces)
                or len(set(namespaces)) != len(namespaces)):
            raise FederationError("invalid peer namespace descriptor")
        versions = descriptor.get("protocol_versions", [])
        if (not isinstance(versions, list) or not 1 <= len(versions) <= 16
                or any(not isinstance(x, str) or not 1 <= len(x) <= 64 for x in versions)
                or len(set(versions)) != len(versions) or PROTOCOL_VERSION not in versions):
            raise FederationError("no mutually supported federation protocol version")
        return peer_id, config, key

    def create_challenge(self, remote_peer_id: str) -> dict[str, Any]:
        config = self.trusted_peers.get(remote_peer_id)
        if not config or config["revoked"]:
            raise FederationError("unknown or revoked peer")
        nonce = secrets.token_urlsafe(24)
        now = int(self.clock())
        with self.store.db:
            self.store.db.execute("BEGIN IMMEDIATE")
            self.store.db.execute(
                "DELETE FROM federation_challenges WHERE created_at < ?",
                (now - CHALLENGE_TTL_SECONDS,),
            )
            global_pending = self.store.db.execute(
                "SELECT COUNT(*) FROM federation_challenges WHERE consumed=0"
            ).fetchone()[0]
            peer_pending = self.store.db.execute(
                "SELECT COUNT(*) FROM federation_challenges WHERE peer_id=? AND direction='outbound' AND consumed=0",
                (remote_peer_id,),
            ).fetchone()[0]
            if global_pending >= MAX_PENDING_CHALLENGES_GLOBAL:
                raise FederationError("global pending challenge limit reached")
            if peer_pending >= MAX_PENDING_OUTBOUND_PER_PEER:
                raise FederationError("outbound pending challenge limit reached for peer")
            self.store.db.execute(
                "INSERT INTO federation_challenges(peer_id,nonce,direction,created_at,consumed) VALUES(?,?,?,?,0)",
                (remote_peer_id, nonce, "outbound", now),
            )
        message = _sign(self.private_key, {
            "message_type": "challenge", "protocol_version": PROTOCOL_VERSION,
            "sender_id": self.peer_id, "receiver_id": remote_peer_id, "nonce": nonce,
            "issued_at": now, "descriptor": self.descriptor(),
        })
        _validate_message(message)
        return message

    def accept_challenge(self, challenge: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(challenge, Mapping):
            raise FederationError("challenge must be an object")
        _validate_message(challenge)
        if challenge.get("message_type") != "challenge" or challenge.get("protocol_version") != PROTOCOL_VERSION:
            raise FederationError("unsupported challenge")
        if challenge.get("receiver_id") != self.peer_id:
            raise FederationError("challenge addressed to another peer")
        peer_id, _config, key = self._trusted_descriptor(challenge.get("descriptor", {}))
        if challenge.get("sender_id") != peer_id:
            raise FederationError("challenge sender and descriptor disagree")
        _verify(key, challenge)
        nonce = challenge.get("nonce")
        issued = challenge.get("issued_at")
        now = int(self.clock())
        if not isinstance(nonce, str) or not 16 <= len(nonce) <= 128:
            raise FederationError("invalid challenge nonce")
        if type(issued) is not int or abs(now - issued) > CHALLENGE_TTL_SECONDS:
            raise FederationError("stale challenge")
        try:
            with self.store.db:
                self.store.db.execute("BEGIN IMMEDIATE")
                self.store.db.execute(
                    "DELETE FROM federation_challenges WHERE created_at < ?",
                    (now - CHALLENGE_TTL_SECONDS,),
                )
                global_pending = self.store.db.execute(
                    "SELECT COUNT(*) FROM federation_challenges WHERE consumed=0"
                ).fetchone()[0]
                peer_pending = self.store.db.execute(
                    "SELECT COUNT(*) FROM federation_challenges WHERE peer_id=? AND direction='inbound' AND consumed=0",
                    (peer_id,),
                ).fetchone()[0]
                if global_pending >= MAX_PENDING_CHALLENGES_GLOBAL:
                    raise FederationError("global pending challenge limit reached")
                if peer_pending >= MAX_PENDING_INBOUND_PER_PEER:
                    raise FederationError("inbound pending challenge limit reached for peer")
                self.store.db.execute(
                    "INSERT INTO federation_challenges(peer_id,nonce,direction,created_at,consumed) VALUES(?,?,?,?,0)",
                    (peer_id, nonce, "inbound", issued),
                )
        except FederationError:
            raise
        except Exception as exc:
            raise FederationError("challenge replay rejected") from exc
        acknowledgement = _sign(self.private_key, {
            "message_type": "challenge_ack", "protocol_version": PROTOCOL_VERSION,
            "sender_id": self.peer_id, "receiver_id": peer_id, "nonce": nonce,
            "issued_at": now, "descriptor": self.descriptor(),
        })
        _validate_message(acknowledgement)
        return acknowledgement

    def verify_challenge_ack(self, remote_peer_id: str, challenge: Mapping[str, Any],
                             acknowledgement: Mapping[str, Any]) -> None:
        if not isinstance(acknowledgement, Mapping) or acknowledgement.get("message_type") != "challenge_ack":
            raise FederationError("invalid challenge acknowledgement")
        _validate_message(acknowledgement)
        if acknowledgement.get("protocol_version") != PROTOCOL_VERSION:
            raise FederationError("incompatible challenge acknowledgement version")
        if acknowledgement.get("sender_id") != remote_peer_id or acknowledgement.get("receiver_id") != self.peer_id:
            raise FederationError("challenge acknowledgement peer binding mismatch")
        if acknowledgement.get("nonce") != challenge.get("nonce"):
            raise FederationError("challenge acknowledgement nonce mismatch")
        ack_peer, _config, key = self._trusted_descriptor(acknowledgement.get("descriptor", {}))
        if ack_peer != remote_peer_id:
            raise FederationError("challenge acknowledgement descriptor mismatch")
        _verify(key, acknowledgement)
        if abs(int(self.clock()) - int(acknowledgement.get("issued_at", 0))) > CHALLENGE_TTL_SECONDS:
            raise FederationError("stale challenge acknowledgement")
        with self.store.db:
            changed = self.store.db.execute(
                "UPDATE federation_challenges SET consumed=1 WHERE peer_id=? AND nonce=? AND direction='outbound' AND consumed=0",
                (remote_peer_id, challenge.get("nonce")),
            ).rowcount
            if changed != 1:
                raise FederationError("unknown or replayed outbound challenge")

    def append_assertion(self, envelope: Mapping[str, Any]) -> dict[str, Any]:
        """Append a local claim with a durable origin-node signature for later relay."""
        if not isinstance(envelope, Mapping):
            raise FederationError("assertion envelope must be an object")
        record = OracleAssertionStore.validate(envelope)
        namespace = record["graph"]["namespace_id"]
        try:
            grant_id = self.authority.require(self.peer_id, "assertion.append", "namespace", namespace)
        except AuthorityError as exc:
            raise FederationError(str(exc)) from exc
        authority_ref = record.get("authority", {}).get("authority_ref")
        if not authority_ref or authority_ref == "urn:venice:authority:unverified":
            record["authority"]["authority_ref"] = grant_id
        integrity = record["integrity"]
        if integrity.get("origin_peer") or integrity.get("signature"):
            raise FederationError("new local assertions must not arrive with a pre-populated origin identity or signature")
        integrity["origin_peer"] = self.peer_id
        integrity["signature"] = None
        integrity["content_digest"] = None
        record = OracleAssertionStore.validate(record)
        signed_body = json.loads(json.dumps(record))
        signed_body["integrity"]["content_digest"] = None
        signed_body["integrity"]["signature"] = None
        record["integrity"]["signature"] = _b64encode(self.private_key.sign(canonical_json(signed_body)))
        saved = self.store.add_assertion(record)
        self.authority.record_event(
            "assertion.appended", "assertion", saved["assertion_id"], actor=self.peer_id,
            actor_type="service", authority_basis="owner-issued assertion.append grant",
            scope="namespace:" + namespace, grant_id=grant_id,
            details="Local assertion appended with an origin-node signature.",
            evidence_value=saved["integrity"]["content_digest"],
        )
        return saved

    def _verify_origin_signature(self, envelope: Mapping[str, Any]) -> None:
        integrity = envelope.get("integrity")
        if not isinstance(integrity, Mapping):
            raise FederationError("assertion integrity block is required")
        origin_peer = integrity.get("origin_peer")
        signature = integrity.get("signature")
        if not isinstance(origin_peer, str) or not origin_peer or not isinstance(signature, str) or not signature:
            raise FederationError("federated assertion must carry an origin peer and signature")
        if origin_peer == self.peer_id:
            key = self.private_key.public_key()
        else:
            config = self.trusted_peers.get(origin_peer)
            if not config or config["revoked"]:
                raise FederationError("assertion origin is not locally pinned and active")
            key = _public_key(config["public_key"])
        signed_body = json.loads(json.dumps(envelope))
        signed_body["integrity"]["content_digest"] = None
        signed_body["integrity"]["signature"] = None
        try:
            key.verify(_b64decode(signature), canonical_json(signed_body))
        except (InvalidSignature, ValueError) as exc:
            raise FederationError("assertion origin signature verification failed") from exc

    def srr_adapter(self, principal_id: str | None = None):
        """Return the Kernel SRR facade wired to this node's authority and signer."""
        from prototypes.srr.compat import SrrCompatibilityAdapter
        return SrrCompatibilityAdapter(
            self.store, authority=self.authority, writer=self.append_assertion,
            principal_id=principal_id or self.peer_id,
        )

    def _require_lifecycle_authority(self, assertion_id: str, namespace: str,
                                     history: list[Mapping[str, Any]]) -> None:
        for lifecycle in history:
            status = lifecycle.get("status")
            if status not in TERMINAL_STATUSES:
                continue
            if status != "revoked":
                raise FederationError("lifecycle status has no federated governance event contract")
            actor = lifecycle.get("actor_ref")
            reason = lifecycle.get("reason")
            rows = self.store.db.execute(
                "SELECT event_json FROM governance_events WHERE event_type='assertion.revoked' AND subject_id=?",
                (assertion_id,),
            ).fetchall()
            authorized = False
            for row in rows:
                try:
                    event = json.loads(row["event_json"])
                except (ValueError, TypeError):
                    continue
                if (
                    event.get("event_type") == "assertion.revoked"
                    and event.get("subject", {}).get("id") == assertion_id
                    and (
                        event.get("actor", {}).get("principal") == actor
                        or "peer:" + str(event.get("actor", {}).get("principal", "")) == actor
                    )
                    and event.get("authority", {}).get("scope") == "namespace:" + namespace
                    and event.get("authority", {}).get("grant_id")
                    and event.get("outcome", {}).get("details") == reason
                    and self.authority.verify_historical_grant(
                        event["authority"]["grant_id"],
                        event["actor"]["principal"],
                        {"assertion.revoke", "federation.lifecycle.revoke"},
                        "namespace", namespace, event["occurred_at"],
                    )
                ):
                    authorized = True
                    break
            if not authorized:
                raise FederationError("terminal lifecycle event lacks a matching persisted authority receipt")

    def _make_bundle(self, remote_peer_id: str, nonce: str) -> dict[str, Any]:
        records = []
        export_grants = {}
        for namespace in sorted(self.owned_namespaces):
            try:
                export_grants[namespace] = self.authority.require(self.peer_id, "federation.export", "namespace", namespace)
            except AuthorityError as exc:
                raise FederationError(str(exc)) from exc
            rows = self.store.find(namespace_id=namespace, limit=self.max_batch + 1)
            for row in rows:
                envelope = {key: value for key, value in row.items() if key != "current_status"}
                self._verify_origin_signature(envelope)
                if len(records) >= self.max_batch:
                    raise FederationError("batch limit exceeded; paginate before retrying")
                envelope = dict(row)
                current_status = envelope.pop("current_status")
                records.append({
                    "envelope": envelope,
                    "current_status": current_status,
                    "lifecycle_history": self.store.lifecycle_history(row["assertion_id"]),
                })
        bundle = _sign(self.private_key, {
            "message_type": "assertion_bundle", "protocol_version": PROTOCOL_VERSION,
            "sender_id": self.peer_id, "receiver_id": remote_peer_id, "nonce": nonce,
            "issued_at": int(self.clock()), "descriptor": self.descriptor(),
            "records": records,
        })
        _validate_message(bundle)
        for namespace, grant_id in export_grants.items():
            self.authority.record_event(
                "federation.bundle.exported", "peer", remote_peer_id, actor=self.peer_id,
                actor_type="service", authority_basis="owner-issued federation.export grant",
                scope="namespace:" + namespace, grant_id=grant_id,
                details="Signed assertion bundle prepared for a pinned federation peer.",
                evidence_value="sha256:" + hashlib.sha256(canonical_json(bundle)).hexdigest(),
            )
        return bundle

    def receive_bundle(self, bundle: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(bundle, Mapping):
            raise FederationError("bundle must be an object")
        _validate_message(bundle)
        if bundle.get("message_type") != "assertion_bundle" or bundle.get("protocol_version") != PROTOCOL_VERSION:
            raise FederationError("unsupported assertion bundle")
        if bundle.get("receiver_id") != self.peer_id:
            raise FederationError("bundle addressed to another peer")
        peer_id, config, key = self._trusted_descriptor(bundle.get("descriptor", {}))
        if bundle.get("sender_id") != peer_id:
            raise FederationError("bundle sender and descriptor disagree")
        _verify(key, bundle)
        issued = bundle.get("issued_at")
        now = int(self.clock())
        if type(issued) is not int or abs(now - issued) > CHALLENGE_TTL_SECONDS:
            raise FederationError("stale assertion bundle")
        records = bundle.get("records")
        nonce = bundle.get("nonce")
        if not isinstance(records, list) or len(records) > self.max_batch:
            raise FederationError("invalid or oversized assertion batch")
        if not isinstance(nonce, str) or not 16 <= len(nonce) <= 128:
            raise FederationError("bundle nonce is required and must be bounded")
        challenge = self.store.db.execute(
            "SELECT consumed,created_at FROM federation_challenges WHERE peer_id=? AND nonce=? AND direction='inbound'",
            (peer_id, nonce),
        ).fetchone()
        if challenge is None or challenge["consumed"]:
            raise FederationError("bundle replay or missing handshake")
        if abs(now - int(challenge["created_at"])) > CHALLENGE_TTL_SECONDS:
            raise FederationError("handshake expired")
        allowed = config["namespaces"]
        seen_ids: set[str] = set()
        inserted = duplicates = lifecycle_applied = lifecycle_ignored = 0
        conflicts: list[str] = []
        prepared = []
        for item in records:
            if not isinstance(item, dict) or not isinstance(item.get("envelope"), dict):
                raise FederationError("malformed assertion record")
            envelope = item["envelope"]
            assertion_id = envelope.get("assertion_id")
            if not isinstance(assertion_id, str) or assertion_id in seen_ids:
                raise FederationError("duplicate or invalid assertion ID in bundle")
            seen_ids.add(assertion_id)
            validated = OracleAssertionStore.validate(envelope)
            namespace = validated["graph"]["namespace_id"]
            if not isinstance(namespace, str) or not namespace or namespace not in allowed:
                raise FederationError("peer is not authorized to publish this namespace")
            try:
                import_grant_id = self.authority.require(peer_id, "federation.import", "namespace", namespace)
            except AuthorityError as exc:
                raise FederationError(str(exc)) from exc
            incoming_status = item.get("current_status")
            if not isinstance(incoming_status, str) or incoming_status not in STATUSES:
                raise FederationError("invalid lifecycle status")
            history = item.get("lifecycle_history", [])
            if not isinstance(history, list) or len(history) > 1000 or any(not isinstance(event, dict) for event in history):
                raise FederationError("invalid lifecycle history")
            incoming_digest = envelope.get("integrity", {}).get("content_digest")
            if incoming_digest != validated["integrity"]["content_digest"]:
                raise FederationError("assertion content digest mismatch")
            self._verify_origin_signature(validated)
            initial_status = validated["lifecycle"]["assertion_status"]
            if initial_status != "recorded" and namespace not in config["revoke_namespaces"]:
                raise FederationError("peer cannot import a pre-revoked assertion in this namespace")
            prepared.append((validated, incoming_status, namespace, incoming_digest, item.get("lifecycle_history", []), import_grant_id))

        for envelope, incoming_status, namespace, digest, history, import_grant_id in prepared:
            assertion_id = envelope["assertion_id"]
            try:
                local = self.store.get_assertion(assertion_id)
            except KeyError:
                self.store.add_assertion(envelope)
                inserted += 1
                local = self.store.get_assertion(assertion_id)
                self.authority.record_event(
                    "assertion.replicated", "assertion", assertion_id, actor=peer_id,
                    actor_type="service", authority_basis="owner-issued federation.import grant",
                    scope="namespace:" + namespace, grant_id=import_grant_id,
                    details="Assertion replicated from a pinned peer; provenance remains a claim.",
                    evidence_value=digest,
                )
            else:
                if local["integrity"]["content_digest"] != digest:
                    with self.store.db:
                        self.store.db.execute(
                            "INSERT INTO federation_conflicts(peer_id,assertion_id,local_digest,remote_digest,observed_at) VALUES(?,?,?,?,?)",
                            (peer_id, assertion_id, local["integrity"]["content_digest"], digest, now),
                        )
                    conflicts.append(assertion_id)
                    continue
                duplicates += 1

            local_status = local["current_status"]
            if incoming_status != local_status:
                can_revoke = (
                    namespace in config["revoke_namespaces"]
                    and self.authority.authorize(peer_id, "federation.lifecycle.revoke", "namespace", namespace)
                )
                if can_revoke and incoming_status in TERMINAL_STATUSES and local_status not in TERMINAL_STATUSES:
                    refs = [str(event.get("event_id")) for event in history if event.get("event_id") is not None]
                    revoke_grant_id = self.authority.require(peer_id, "federation.lifecycle.revoke", "namespace", namespace)
                    self.store.append_lifecycle_event(
                        assertion_id, incoming_status, event_type="federated_lifecycle",
                        actor_ref="peer:" + peer_id,
                        reason="authorized namespace lifecycle update received through signed federation bundle",
                        evidence_refs=refs[:32],
                    )
                    self.authority.record_event(
                        "assertion.revoked", "assertion", assertion_id, actor=peer_id,
                        actor_type="service", authority_basis="owner-issued federation.lifecycle.revoke grant",
                        scope="namespace:" + namespace, grant_id=revoke_grant_id,
                        details="Terminal lifecycle state applied from an authorized peer.",
                        evidence_value=digest,
                    )
                    lifecycle_applied += 1
                else:
                    lifecycle_ignored += 1
            with self.store.db:
                self.store.db.execute(
                    "INSERT OR REPLACE INTO federation_imports(peer_id,assertion_id,content_digest,received_at) VALUES(?,?,?,?)",
                    (peer_id, assertion_id, digest, now),
                )

        bundle_digest = "sha256:" + hashlib.sha256(canonical_json(bundle)).hexdigest()
        with self.store.db:
            self.store.db.execute(
                "INSERT INTO federation_inbox(peer_id,nonce,bundle_digest,received_at) VALUES(?,?,?,?)",
                (peer_id, nonce, bundle_digest, now),
            )
            self.store.db.execute(
                "UPDATE federation_challenges SET consumed=1 WHERE peer_id=? AND nonce=? AND direction='inbound'",
                (peer_id, nonce),
            )
            self.store.db.execute(
                "INSERT INTO federation_peer_state(peer_id,last_success_at,protocol_version,last_bundle_digest) VALUES(?,?,?,?) "
                "ON CONFLICT(peer_id) DO UPDATE SET last_success_at=excluded.last_success_at, "
                "protocol_version=excluded.protocol_version,last_bundle_digest=excluded.last_bundle_digest",
                (peer_id, now, PROTOCOL_VERSION, bundle_digest),
            )
        self.authority.record_event(
            "federation.bundle.imported", "peer", peer_id, actor=peer_id,
            actor_type="service", authority_basis="owner-issued federation.import grant",
            scope="peer:" + peer_id,
            details=f"Signed bundle accepted: {inserted} new, {duplicates} duplicates, {conflicts} conflicts, {lifecycle_applied} lifecycle updates, {lifecycle_ignored} lifecycle updates ignored.",
            evidence_value=bundle_digest,
        )
        return {
            "peer_id": peer_id, "inserted": inserted, "duplicates": duplicates,
            "lifecycle_applied": lifecycle_applied, "lifecycle_ignored": lifecycle_ignored,
            "conflicts": conflicts, "accepted": inserted + duplicates,
            "protocol_version": PROTOCOL_VERSION,
        }

    def peer_status(self, remote_peer_id: str, *, freshness_seconds: int = 300) -> dict[str, Any]:
        """Report synchronization freshness only; it is not a trust or authority grant."""
        if not 1 <= freshness_seconds <= 86400:
            raise FederationError("freshness_seconds must be between 1 and 86400")
        row = self.store.db.execute(
            "SELECT last_success_at,protocol_version FROM federation_peer_state WHERE peer_id=?",
            (remote_peer_id,),
        ).fetchone()
        if row is None:
            return {"peer_id": remote_peer_id, "known": False, "fresh": False, "last_success_at": None}
        age = max(0, int(self.clock()) - int(row["last_success_at"]))
        return {
            "peer_id": remote_peer_id, "known": True, "fresh": age <= freshness_seconds,
            "last_success_at": int(row["last_success_at"]), "age_seconds": age,
            "protocol_version": row["protocol_version"],
        }

    def synchronize(self, remote: "FederationNode") -> dict[str, Any]:
        """Test/local transport harness; production transports call the same signed steps."""
        challenge_a = self.create_challenge(remote.peer_id)
        ack_a = remote.accept_challenge(challenge_a)
        self.verify_challenge_ack(remote.peer_id, challenge_a, ack_a)
        result_b = remote.receive_bundle(self._make_bundle(remote.peer_id, challenge_a["nonce"]))

        challenge_b = remote.create_challenge(self.peer_id)
        ack_b = self.accept_challenge(challenge_b)
        remote.verify_challenge_ack(self.peer_id, challenge_b, ack_b)
        result_a = self.receive_bundle(remote._make_bundle(self.peer_id, challenge_b["nonce"]))
        return {"sent_to_remote": result_b, "received_from_remote": result_a}


class FederationHTTPClient:
    """One-direction HTTPS/loopback client; each peer initiates its own sync."""

    def __init__(self, node: FederationNode, base_url: str, *, timeout: float = 8.0,
                 ssl_context=None):
        from urllib.parse import urlparse
        parsed = urlparse(base_url)
        if (parsed.scheme not in ("https", "http") or not parsed.netloc or parsed.path not in ("", "/")
                or parsed.query or parsed.fragment or parsed.username or parsed.password):
            raise FederationError("base_url must be an absolute HTTP(S) origin")
        if parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
            raise FederationError("non-loopback federation requires HTTPS")
        if not 0.5 <= timeout <= 30:
            raise FederationError("timeout must be between 0.5 and 30 seconds")
        self.node = node
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.ssl_context = ssl_context

    def _request(self, path: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        import urllib.error
        import urllib.request
        if payload is None:
            request = urllib.request.Request(self.base_url + path, headers={"Accept": "application/json"})
        else:
            raw = canonical_json(payload)
            request = urllib.request.Request(
                self.base_url + path, data=raw, method="POST",
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout, context=self.ssl_context) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise FederationError("federation transport request failed") from exc
        if not isinstance(body, dict):
            raise FederationError("remote federation response must be a JSON object")
        if "error" in body:
            raise FederationError(str(body["error"]))
        return body

    def sync_once(self, remote_peer_id: str) -> dict[str, Any]:
        remote_descriptor = self._request("/v1/federation/descriptor").get("descriptor", {})
        descriptor_peer, _config, _key = self.node._trusted_descriptor(remote_descriptor)
        if descriptor_peer != remote_peer_id:
            raise FederationError("remote endpoint identity does not match configured peer")
        challenge = self.node.create_challenge(remote_peer_id)
        acknowledgement = self._request("/v1/federation/challenge", challenge)
        self.node.verify_challenge_ack(remote_peer_id, challenge, acknowledgement)
        bundle = self.node._make_bundle(remote_peer_id, challenge["nonce"])
        remote_result = self._request("/v1/federation/sync", bundle)
        return {"remote_peer_id": remote_peer_id, "remote_result": remote_result}


class FederationHTTPApp:
    """Small WSGI adapter. Put behind HTTPS; signed peer messages are mandatory."""

    def __init__(self, node: FederationNode, *, max_body_bytes: int = 2_000_000):
        if type(max_body_bytes) is not int or not 1024 <= max_body_bytes <= 10_000_000:
            raise FederationError("max_body_bytes must be between 1024 and 10000000")
        self.node = node
        self.max_body_bytes = max_body_bytes

    def __call__(self, environ, start_response):
        import ipaddress
        from urllib.parse import unquote
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = unquote(environ.get("PATH_INFO", "/"))

        def respond(status: str, payload: dict[str, Any]):
            body = canonical_json(payload)
            start_response(status, [
                ("Content-Type", "application/json; charset=utf-8"),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
            ])
            return [body]

        if path == "/healthz" and method == "GET":
            return respond("200 OK", {"status": "ok", "service": "venice-oracle-federation", "protocol": PROTOCOL_VERSION})
        if path == "/v1/federation/descriptor" and method == "GET":
            remote = environ.get("REMOTE_ADDR", "")
            try:
                loopback = ipaddress.ip_address(remote).is_loopback
            except ValueError:
                loopback = False
            if environ.get("wsgi.url_scheme") != "https" and not loopback:
                return respond("400 Bad Request", {"error": "https_required"})
            return respond("200 OK", {"descriptor": self.node.descriptor()})
        if path not in ("/v1/federation/challenge", "/v1/federation/sync"):
            return respond("404 Not Found", {"error": "not_found"})
        if method != "POST":
            return respond("405 Method Not Allowed", {"error": "method_not_allowed"})
        remote = environ.get("REMOTE_ADDR", "")
        try:
            loopback = ipaddress.ip_address(remote).is_loopback
        except ValueError:
            loopback = False
        if environ.get("wsgi.url_scheme") != "https" and not loopback:
            return respond("400 Bad Request", {"error": "https_required"})
        if environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower() != "application/json":
            return respond("415 Unsupported Media Type", {"error": "application_json_required"})
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
            if length <= 0 or length > self.max_body_bytes:
                return respond("413 Payload Too Large", {"error": "invalid_body_size"})
            raw = environ["wsgi.input"].read(length)
            message = json.loads(raw)
            if not isinstance(message, dict):
                raise FederationError("JSON message must be an object")
            if path.endswith("/challenge"):
                return respond("200 OK", self.node.accept_challenge(message))
            return respond("200 OK", self.node.receive_bundle(message))
        except (ValueError, TypeError, json.JSONDecodeError, FederationError) as exc:
            return respond("400 Bad Request", {"error": str(exc)})
