"""SQLite-backed append-only assertion registry with indexed RDF lookups."""
from __future__ import annotations
import hashlib, json, sqlite3
from collections import deque
from pathlib import Path
from typing import Any, Iterable, Mapping

class AssertionError(ValueError):
    """Invalid assertion envelope or lifecycle operation."""

STATUSES = {"recorded", "disputed", "superseded", "revoked", "expired", "rejected"}
REQUIRED_TOP = ("envelope_version","assertion_id","graph","triple","scope","reporter","authority","evidence","validity","semantics","lifecycle","verification","integrity")

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def _digest(envelope: Mapping[str, Any]) -> str:
    body = json.loads(json.dumps(envelope))
    body["integrity"].pop("content_digest", None)
    body["integrity"].pop("signature", None)
    return "sha256:" + hashlib.sha256(_canonical(body)).hexdigest()

def _term(term: Any, field: str) -> dict[str, Any]:
    if not isinstance(term, Mapping):
        raise AssertionError(f"{field} must be a typed term object")
    kind, value = term.get("term_type"), term.get("value")
    if kind not in {"iri", "literal"} or not isinstance(value, str) or not 1 <= len(value) <= 2048:
        raise AssertionError(f"{field} requires term_type iri|literal and a 1..2048 character value")
    if kind == "iri" and (term.get("datatype") is not None or term.get("language") is not None):
        raise AssertionError(f"{field} IRI terms cannot carry literal metadata")
    result = {"term_type": kind, "value": value}
    if kind == "literal":
        datatype, language = term.get("datatype"), term.get("language")
        if datatype is not None and language is not None:
            raise AssertionError(f"{field} cannot have both datatype and language")
        if datatype is not None:
            if not isinstance(datatype, str) or not 1 <= len(datatype) <= 256:
                raise AssertionError(f"{field}.datatype must be a 1..256 character string")
            result["datatype"] = datatype
        if language is not None:
            if not isinstance(language, str) or not 1 <= len(language) <= 64:
                raise AssertionError(f"{field}.language must be a 1..64 character string")
            result["language"] = language
    return result

def _term_key(term: Mapping[str, Any]) -> str:
    return _canonical(_term(term, "lookup term")).decode("utf-8")

class OracleAssertionStore:
    """One SQLite connection per instance. Stores claims; does not authenticate them."""
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        if self.path != ":memory:":
            self.db.execute("PRAGMA journal_mode = WAL")
            self.db.execute("PRAGMA synchronous = FULL")
        self._schema()

    def close(self) -> None: self.db.close()
    def __enter__(self): return self
    def __exit__(self, *_): self.close()

    def _schema(self) -> None:
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS assertion_records (
          assertion_id TEXT PRIMARY KEY, namespace_id TEXT NOT NULL, graph_id TEXT NOT NULL,
          subject_key TEXT NOT NULL, predicate_key TEXT NOT NULL, object_key TEXT NOT NULL,
          envelope_json TEXT NOT NULL, content_digest TEXT NOT NULL,
          recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        );
        CREATE INDEX IF NOT EXISTS idx_assertion_subject ON assertion_records(namespace_id,graph_id,subject_key,predicate_key);
        CREATE INDEX IF NOT EXISTS idx_assertion_object ON assertion_records(namespace_id,graph_id,object_key,predicate_key);
        CREATE INDEX IF NOT EXISTS idx_assertion_predicate ON assertion_records(namespace_id,graph_id,predicate_key);
        CREATE TABLE IF NOT EXISTS lifecycle_events (
          event_id INTEGER PRIMARY KEY AUTOINCREMENT,
          assertion_id TEXT NOT NULL REFERENCES assertion_records(assertion_id),
          event_type TEXT NOT NULL, status TEXT NOT NULL, event_json TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        );
        CREATE INDEX IF NOT EXISTS idx_lifecycle_assertion ON lifecycle_events(assertion_id,event_id);
        CREATE TRIGGER IF NOT EXISTS trg_assertions_no_update
          BEFORE UPDATE ON assertion_records BEGIN SELECT RAISE(ABORT,'assertion records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_assertions_no_delete
          BEFORE DELETE ON assertion_records BEGIN SELECT RAISE(ABORT,'assertion records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_lifecycle_no_update
          BEFORE UPDATE ON lifecycle_events BEGIN SELECT RAISE(ABORT,'lifecycle events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_lifecycle_no_delete
          BEFORE DELETE ON lifecycle_events BEGIN SELECT RAISE(ABORT,'lifecycle events are append-only'); END;
        """)

    @staticmethod
    def validate(envelope: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(envelope, Mapping): raise AssertionError("envelope must be an object")
        missing = [k for k in REQUIRED_TOP if k not in envelope]
        if missing: raise AssertionError("missing envelope fields: " + ", ".join(missing))
        result = json.loads(json.dumps(envelope))
        if not isinstance(result["assertion_id"], str) or not result["assertion_id"]:
            raise AssertionError("assertion_id must be a non-empty stable identifier")
        required = {"graph":("namespace_id","graph_id"),"triple":("subject","predicate","object"),"validity":("asserted_at",),"lifecycle":("assertion_status",)}
        for parent, keys in required.items():
            if not isinstance(result[parent],dict): raise AssertionError(f"{parent} must be an object")
            absent=[k for k in keys if not result[parent].get(k)]
            if absent: raise AssertionError(f"{parent} missing: "+", ".join(absent))
        for key in ("namespace_id", "graph_id"):
            value = result["graph"][key]
            if not isinstance(value, str) or not 1 <= len(value) <= 512:
                raise AssertionError(f"graph.{key} must be a 1..512 character string")
        for key in ("subject","predicate","object"):
            result["triple"][key]=_term(result["triple"][key],"triple."+key)
        for key in ("scope","reporter","authority","semantics","verification","integrity"):
            if not isinstance(result[key],dict): raise AssertionError(f"{key} must be an object")
        if not isinstance(result["evidence"],list) or len(result["evidence"]) > 1000:
            raise AssertionError("evidence must be an array of at most 1000 items")
        if any(not isinstance(item, dict) for item in result["evidence"]):
            raise AssertionError("evidence items must be objects")
        for key in ("supersedes", "revokes"):
            if key not in result["lifecycle"]:
                result["lifecycle"][key] = []
            if not isinstance(result["lifecycle"][key], list) or len(result["lifecycle"][key]) > 1000:
                raise AssertionError(f"lifecycle.{key} must be an array of at most 1000 items")
        status = result["lifecycle"]["assertion_status"]
        if not isinstance(status, str) or status not in STATUSES:
            raise AssertionError("unsupported assertion status")
        if not isinstance(result["validity"]["asserted_at"],str):
            raise AssertionError("validity.asserted_at must be an ISO-8601 string")
        result["integrity"]["content_digest"]=_digest(result)
        return result

    def add_assertion(self, envelope: Mapping[str, Any]) -> dict[str, Any]:
        """Immutable ID/content; identical replay is idempotent, changed content is rejected."""
        record=self.validate(envelope); triple=record["triple"]; graph=record["graph"]
        aid=record["assertion_id"]; digest=record["integrity"]["content_digest"]
        payload=_canonical(record).decode("utf-8")
        with self.db:
            old=self.db.execute("SELECT content_digest FROM assertion_records WHERE assertion_id=?",(aid,)).fetchone()
            if old:
                if old["content_digest"] != digest: raise AssertionError("assertion_id already exists with different content")
                return self.get_assertion(aid)
            self.db.execute("""INSERT INTO assertion_records
              (assertion_id,namespace_id,graph_id,subject_key,predicate_key,object_key,envelope_json,content_digest)
              VALUES(?,?,?,?,?,?,?,?)""",
              (aid,graph["namespace_id"],graph["graph_id"],_term_key(triple["subject"]),_term_key(triple["predicate"]),_term_key(triple["object"]),payload,digest))
            status=record["lifecycle"]["assertion_status"]
            event={"event_type":"recorded","status":status,"source":"assertion-envelope"}
            self.db.execute("INSERT INTO lifecycle_events(assertion_id,event_type,status,event_json) VALUES(?,?,?,?)",
              (aid,"recorded",status,_canonical(event).decode("utf-8")))
        return self.get_assertion(aid)

    def get_assertion(self, assertion_id: str) -> dict[str, Any]:
        row=self.db.execute("SELECT envelope_json FROM assertion_records WHERE assertion_id=?",(assertion_id,)).fetchone()
        if row is None: raise KeyError(assertion_id)
        result=json.loads(row["envelope_json"]); result["current_status"]=self.current_status(assertion_id); return result

    def current_status(self, assertion_id: str) -> str:
        row=self.db.execute("SELECT status FROM lifecycle_events WHERE assertion_id=? ORDER BY event_id DESC LIMIT 1",(assertion_id,)).fetchone()
        if row is None: raise KeyError(assertion_id)
        return str(row["status"])

    def append_lifecycle_event(self, assertion_id: str, status: str, *, event_type: str="status_changed",
        actor_ref: str|None=None, reason: str="", evidence_refs: Iterable[str]=()) -> dict[str,Any]:
        """Append lifecycle history; original envelope is never rewritten."""
        if status not in STATUSES: raise AssertionError("unsupported assertion status")
        current = self.current_status(assertion_id)
        if current in {"superseded", "revoked", "expired", "rejected"}:
            raise AssertionError("terminal assertion status cannot be changed")
        event={"event_type":event_type,"status":status,"actor_ref":actor_ref,"reason":reason,"evidence_refs":list(evidence_refs)}
        with self.db:
            self.db.execute("INSERT INTO lifecycle_events(assertion_id,event_type,status,event_json) VALUES(?,?,?,?)",
              (assertion_id,event_type,status,_canonical(event).decode("utf-8")))
        return {"assertion_id":assertion_id,**event}

    def lifecycle_history(self, assertion_id: str) -> list[dict[str,Any]]:
        self.get_assertion(assertion_id)
        rows=self.db.execute("SELECT event_id,event_json,created_at FROM lifecycle_events WHERE assertion_id=? ORDER BY event_id",(assertion_id,)).fetchall()
        return [{"event_id":r["event_id"],"created_at":r["created_at"],**json.loads(r["event_json"])} for r in rows]

    def find(self, *, subject: Mapping[str,Any]|None=None, predicate: Mapping[str,Any]|None=None,
        object: Mapping[str,Any]|None=None, namespace_id: str|None=None, graph_id: str|None=None,
        include_statuses: Iterable[str]|None=None, limit: int=100) -> list[dict[str,Any]]:
        """Exact typed-term conjunctive lookup; no inference or local-name matching."""
        if not 1<=limit<=1000: raise AssertionError("limit must be between 1 and 1000")
        clauses=[]; params=[]
        for col,term in (("subject_key",subject),("predicate_key",predicate),("object_key",object)):
            if term is not None: clauses.append(col+"=?"); params.append(_term_key(term))
        for col,val in (("namespace_id",namespace_id),("graph_id",graph_id)):
            if val is not None: clauses.append(col+"=?"); params.append(val)
        if include_statuses is not None:
            allowed=set(include_statuses)
            if not allowed:
                return []
            if not allowed.issubset(STATUSES):
                raise AssertionError("include_statuses contains an unsupported lifecycle status")
            placeholders=",".join("?" for _ in allowed)
            clauses.append(
                "(SELECT status FROM lifecycle_events WHERE assertion_id=assertion_records.assertion_id "
                "ORDER BY event_id DESC LIMIT 1) IN ("+placeholders+")"
            )
            params.extend(sorted(allowed))
        sql="SELECT assertion_id FROM assertion_records"+((" WHERE "+" AND ".join(clauses)) if clauses else "")
        sql+=" ORDER BY recorded_at,assertion_id LIMIT ?"; params.append(limit)
        rows=self.db.execute(sql,params).fetchall()
        return [self.get_assertion(r["assertion_id"]) for r in rows]

    def reverse_lookup(self,target: Mapping[str,Any],*,predicate: Mapping[str,Any]|None=None,
        namespace_id: str|None=None,graph_id: str|None=None,limit: int=100)->list[dict[str,Any]]:
        """Incoming edges whose object is exactly target."""
        return self.find(object=target,predicate=predicate,namespace_id=namespace_id,graph_id=graph_id,limit=limit)

    def forward_lookup(self,source: Mapping[str,Any],*,predicate: Mapping[str,Any]|None=None,
        namespace_id: str|None=None,graph_id: str|None=None,limit: int=100)->list[dict[str,Any]]:
        """Outgoing edges whose subject is exactly source."""
        return self.find(subject=source,predicate=predicate,namespace_id=namespace_id,graph_id=graph_id,limit=limit)

    def walk(self,start: Mapping[str,Any],*,direction: str="both",max_depth: int=2,max_results: int=100,
        max_work_units: int=1000,namespace_id: str|None=None,graph_id: str|None=None)->dict[str,Any]:
        """Bounded breadth-first traversal over exact typed terms."""
        if direction not in {"out","in","both"}: raise AssertionError("direction must be out, in, or both")
        if not 0<=max_depth<=5 or not 1<=max_results<=500 or not 1<=max_work_units<=10000:
            raise AssertionError("traversal bounds exceeded")
        start=_term(start,"start"); queue=deque([(start,0)]); visited={_term_key(start)}
        edges=[]; work=0; truncated=False
        while queue:
            node,depth=queue.popleft()
            if depth>=max_depth: continue
            searches=[]
            if direction in ("out","both"): searches.append(("out",self.forward_lookup(node,namespace_id=namespace_id,graph_id=graph_id,limit=min(100,max_results))))
            if direction in ("in","both"): searches.append(("in",self.reverse_lookup(node,namespace_id=namespace_id,graph_id=graph_id,limit=min(100,max_results))))
            for way,candidates in searches:
                for edge in candidates:
                    work+=1
                    if work>max_work_units or len(edges)>=max_results: truncated=True; break
                    edges.append({"direction":way,"assertion":edge,"depth":depth+1})
                    nxt=edge["triple"]["object"] if way=="out" else edge["triple"]["subject"]
                    key=_term_key(nxt)
                    if key not in visited: visited.add(key); queue.append((nxt,depth+1))
                if truncated: break
            if truncated: break
        return {"start":start,"direction":direction,"max_depth":max_depth,"edges":edges,"work_units":work,"truncated":truncated}
