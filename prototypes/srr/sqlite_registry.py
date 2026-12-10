"""SQLite-backed persistent SRR with indexed reverse lookup and append-only events."""
from __future__ import annotations
import json
import os
import sqlite3
import threading
from pathlib import Path
try:
    from .semantic_relationship_registry import Assertion, LifecycleEvent, Provenance, RegistryError, Term
except ImportError:  # direct execution from this prototype directory
    from semantic_relationship_registry import Assertion, LifecycleEvent, Provenance, RegistryError, Term


SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS assertions (
  assertion_id TEXT PRIMARY KEY,
  subject_value TEXT NOT NULL,
  predicate_value TEXT NOT NULL,
  object_kind TEXT NOT NULL CHECK(object_kind IN ('iri','literal')),
  object_value TEXT NOT NULL,
  object_datatype TEXT,
  object_language TEXT,
  asserted_by TEXT NOT NULL,
  asserted_at INTEGER NOT NULL,
  source_ref TEXT NOT NULL,
  schema_version TEXT NOT NULL,
  evidence_digest TEXT
);
CREATE TABLE IF NOT EXISTS assertion_lifecycle (
  assertion_id TEXT PRIMARY KEY REFERENCES assertions(assertion_id),
  status TEXT NOT NULL CHECK(status IN ('asserted','revoked','superseded'))
);
CREATE TABLE IF NOT EXISTS lifecycle_events (
  event_id TEXT PRIMARY KEY,
  assertion_id TEXT NOT NULL REFERENCES assertions(assertion_id),
  event TEXT NOT NULL CHECK(event IN ('revoked','superseded')),
  actor TEXT NOT NULL,
  occurred_at INTEGER NOT NULL,
  reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_srr_subject ON assertions(subject_value);
CREATE INDEX IF NOT EXISTS idx_srr_object ON assertions(object_kind,object_value,object_datatype,object_language);
CREATE INDEX IF NOT EXISTS idx_srr_predicate ON assertions(predicate_value);
CREATE INDEX IF NOT EXISTS idx_srr_lifecycle ON assertion_lifecycle(status,assertion_id);
CREATE TRIGGER IF NOT EXISTS trg_srr_assertions_no_update BEFORE UPDATE ON assertions
BEGIN SELECT RAISE(ABORT,'SRR assertions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS trg_srr_assertions_no_delete BEFORE DELETE ON assertions
BEGIN SELECT RAISE(ABORT,'SRR assertions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS trg_srr_events_no_update BEFORE UPDATE ON lifecycle_events
BEGIN SELECT RAISE(ABORT,'SRR lifecycle events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS trg_srr_events_no_delete BEFORE DELETE ON lifecycle_events
BEGIN SELECT RAISE(ABORT,'SRR lifecycle events are append-only'); END;
"""


class SQLiteSrrRegistry:
    def __init__(self, path: str | Path, max_assertions: int = 1_000_000,
                 max_query_limit: int = 100, max_traversal: int = 256):
        if max_assertions < 1 or not 1 <= max_query_limit <= 100 or max_traversal < 1:
            raise ValueError("invalid SRR limits")
        self.path = str(path)
        self.max_assertions = max_assertions
        self.max_query_limit = max_query_limit
        self.max_traversal = max_traversal
        self._lock = threading.RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("PRAGMA busy_timeout=3000")
        self._db.executescript(SCHEMA)

    def close(self):
        with self._lock:
            self._db.close()

    def add(self, assertion: Assertion) -> None:
        assertion.validate()
        if assertion.subject.kind != "iri" or assertion.predicate.kind != "iri":
            raise RegistryError("subject and predicate must be IRIs")
        p = assertion.provenance
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                count = self._db.execute("SELECT COUNT(*) FROM assertions").fetchone()[0]
                if count >= self.max_assertions:
                    raise RegistryError("assertion capacity exceeded")
                self._db.execute(
                    """INSERT INTO assertions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (assertion.assertion_id, assertion.subject.value, assertion.predicate.value,
                     assertion.object.kind, assertion.object.value, assertion.object.datatype,
                     assertion.object.language, p.asserted_by, p.asserted_at, p.source_ref,
                     p.schema_version, p.evidence_digest),
                )
                self._db.execute(
                    "INSERT INTO assertion_lifecycle(assertion_id,status) VALUES(?, 'asserted')",
                    (assertion.assertion_id,),
                )
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def revoke(self, assertion_id: str, actor: str, occurred_at: int, reason: str) -> LifecycleEvent:
        return self._lifecycle_event(assertion_id, "revoked", actor, occurred_at, reason)

    def supersede(self, assertion_id: str, replacement_id: str, actor: str,
                  occurred_at: int, reason: str) -> LifecycleEvent:
        if not self._exists(replacement_id):
            raise RegistryError("replacement assertion does not exist")
        return self._lifecycle_event(assertion_id, "superseded", actor, occurred_at,
                                     f"{reason}; replacement={replacement_id}")

    def _lifecycle_event(self, assertion_id: str, event: str, actor: str,
                         occurred_at: int, reason: str) -> LifecycleEvent:
        if not actor or occurred_at < 0 or not reason:
            raise RegistryError("lifecycle event requires actor, time and reason")
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                row = self._db.execute(
                    "SELECT status FROM assertion_lifecycle WHERE assertion_id=?",
                    (assertion_id,),
                ).fetchone()
                if not row:
                    raise RegistryError("unknown assertion")
                if row["status"] != "asserted":
                    raise RegistryError("assertion is not active")
                event_id = f"evt-{self._db.execute('SELECT COUNT(*)+1 FROM lifecycle_events').fetchone()[0]}"
                self._db.execute(
                    "INSERT INTO lifecycle_events VALUES(?,?,?,?,?,?)",
                    (event_id, assertion_id, event, actor, occurred_at, reason),
                )
                self._db.execute(
                    "UPDATE assertion_lifecycle SET status=? WHERE assertion_id=?",
                    (event, assertion_id),
                )
                self._db.execute("COMMIT")
                return LifecycleEvent(event_id, assertion_id, event, actor, occurred_at, reason)
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def _exists(self, assertion_id: str) -> bool:
        return self._db.execute(
            "SELECT 1 FROM assertions WHERE assertion_id=?", (assertion_id,)
        ).fetchone() is not None

    def _query(self, where: str, values: tuple, limit: int,
               include_inactive: bool = False) -> tuple[Assertion, ...]:
        if not 1 <= limit <= self.max_query_limit:
            raise RegistryError("query limit exceeds configured bound")
        lifecycle = "" if include_inactive else " AND l.status='asserted'"
        sql = f"""SELECT a.*,l.status FROM assertions a
          JOIN assertion_lifecycle l ON l.assertion_id=a.assertion_id
          WHERE {where}{lifecycle}
          ORDER BY a.asserted_at,a.assertion_id LIMIT ?"""
        with self._lock:
            rows = self._db.execute(sql, values + (limit,)).fetchall()
        result = []
        for row in rows:
            object_term = Term(row["object_kind"], row["object_value"],
                               row["object_datatype"], row["object_language"])
            provenance = Provenance(row["asserted_by"], row["asserted_at"],
                                     row["source_ref"], row["schema_version"],
                                     row["evidence_digest"])
            result.append(Assertion(row["assertion_id"], Term("iri", row["subject_value"]),
                                    Term("iri", row["predicate_value"]), object_term, provenance))
        return tuple(result)

    def by_subject(self, subject: Term, limit: int = 50, include_inactive: bool = False):
        if subject.kind != "iri":
            raise RegistryError("subject lookup requires an IRI")
        return self._query("a.subject_value=?", (subject.value,), limit, include_inactive)

    def by_object(self, object_: Term, limit: int = 50, include_inactive: bool = False):
        return self._query(
            "a.object_kind=? AND a.object_value=? AND COALESCE(a.object_datatype,'')=? AND COALESCE(a.object_language,'')=?",
            (object_.kind, object_.value, object_.datatype or "", object_.language or ""),
            limit, include_inactive,
        )

    def by_predicate(self, predicate: Term, limit: int = 50, include_inactive: bool = False):
        if predicate.kind != "iri":
            raise RegistryError("predicate lookup requires an IRI")
        return self._query("a.predicate_value=?", (predicate.value,), limit, include_inactive)

    def walk(self, start: Term, max_depth: int = 3, max_nodes: int = 64):
        if max_depth < 0 or not 1 <= max_nodes <= self.max_traversal:
            raise RegistryError("traversal bound is invalid")
        seen = {start}
        frontier = [(start, 0)]
        while frontier:
            current, depth = frontier.pop(0)
            if depth >= max_depth or current.kind != "iri":
                continue
            for assertion in self.by_subject(current, limit=self.max_query_limit):
                nxt = assertion.object
                if nxt not in seen:
                    if len(seen) >= max_nodes:
                        raise RegistryError("traversal node budget exceeded")
                    seen.add(nxt)
                    frontier.append((nxt, depth + 1))
        return tuple(sorted(seen))

    def event_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM lifecycle_events").fetchone()[0])

    def assertion_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM assertions").fetchone()[0])


def term_to_rust_json(term: Term) -> dict:
    """Match Rust serde's externally-tagged SrrTerm representation."""
    if term.kind == "iri":
        return {"Iri": term.value}
    return {"Literal": {"value": term.value, "datatype": term.datatype, "language": term.language}}


def assertion_to_rust_json(assertion: Assertion, lifecycle: str = "asserted") -> dict:
    p = assertion.provenance
    return {
        "assertion_id": assertion.assertion_id,
        "subject": term_to_rust_json(assertion.subject),
        "predicate": term_to_rust_json(assertion.predicate),
        "object": term_to_rust_json(assertion.object),
        "provenance": {
            "asserted_by": p.asserted_by, "asserted_at": p.asserted_at,
            "source_ref": p.source_ref, "schema_version": p.schema_version,
            "evidence_digest": p.evidence_digest,
        },
        "lifecycle": lifecycle,
    }
