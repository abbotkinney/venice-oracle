"""Local SQLite draft evidence and governance-event journal."""
import hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

class EvidenceStore:
    def __init__(self, path: str | Path):
        self.path=str(path)
        if self.path != ":memory:": Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS evidence (
          evidence_id TEXT PRIMARY KEY, resource_id TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status='draft'), payload_json TEXT NOT NULL,
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS governance_events (
          event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL,
          payload_json TEXT NOT NULL, recorded_at TEXT NOT NULL);
        """)
        self.db.commit()

    def append(self, *, resource_id: str, observation: dict[str,Any], actor: str, authority_id: str) -> str:
        # Identity is derived from stable content, not wall-clock time, so replay is idempotent.
        identity={"resource_id":resource_id,"observation":observation,"actor":actor,"authority_id":authority_id}
        digest=hashlib.sha256(canonical(identity).encode()).hexdigest()
        evidence_id="urn:venice:oracle:evidence:sha256:"+digest
        event_id="urn:venice:oracle:event:sha256:"+hashlib.sha256(("capability.tested:"+evidence_id).encode()).hexdigest()
        existing=self.db.execute("SELECT payload_json FROM evidence WHERE evidence_id=?",(evidence_id,)).fetchone()
        if existing:
            return evidence_id
        now=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
        payload={**identity,"status":"draft","created_at":now}
        event={
          "schema_version":"0.1","event_id":event_id,"event_type":"capability.tested",
          "occurred_at":now,"recorded_at":now,
          "subject":{"kind":"resource","id":resource_id},
          "actor":{"principal":actor,"principal_type":"agent","human_operator":None},
          "authority":{"basis":"local_authority_grant","scope":resource_id,"grant_id":authority_id,
                       "policy_id":None,"policy_version":"0.1"},
          "decision_ref":None,"source":{"system":"venice-oracle-registry-steward","event_id":event_id},
          "evidence":[{"kind":"draft_observation","value":evidence_id,"trust":"observer_verified"}],
          "outcome":{"state":"fixture_interview_completed","verification":"source_reported",
                     "details":"Synthetic local fixture; not a live MCP certification."},
          "review":{"status":"pending","reviewer":None,"reviewed_commit":None,"evidence_ref":evidence_id},
          "deployment":{"status":"not_deployed","environment":None,"evidence_ref":None},
          "correlation":{"command_id":None,"causation_id":None,"correlation_id":evidence_id}}
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?)",
                (evidence_id,resource_id,"draft",canonical(payload),now))
            self.db.execute("INSERT OR IGNORE INTO governance_events VALUES(?,?,?,?)",
                (event_id,"capability.tested",canonical(event),now))
        return evidence_id

    def list_evidence(self,limit: int=100) -> list[dict[str,Any]]:
        if not 1<=limit<=500: raise ValueError("limit must be 1..500")
        rows=self.db.execute("SELECT evidence_id,payload_json FROM evidence ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [{"evidence_id":r["evidence_id"],**json.loads(r["payload_json"])} for r in rows]

    def list_events(self,limit: int=100) -> list[dict[str,Any]]:
        if not 1<=limit<=500: raise ValueError("limit must be 1..500")
        rows=self.db.execute("SELECT payload_json FROM governance_events ORDER BY recorded_at DESC LIMIT ?",(limit,)).fetchall()
        return [json.loads(r["payload_json"]) for r in rows]

    def close(self): self.db.close()
