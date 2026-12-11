"""Local-first Venice Oracle federation core. Oracle owns state; transports carry signed bundles."""
from __future__ import annotations
import base64, hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

class FederationError(ValueError):
    pass

def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical(value)).hexdigest()

class Identity:
    """Ed25519 node identity. Private key is held by caller, never persisted in Oracle."""
    def __init__(self, peer_id: str, private_key: Ed25519PrivateKey):
        if not peer_id: raise FederationError("peer_id required")
        self.peer_id, self._key = peer_id, private_key
    @classmethod
    def generate(cls, peer_id: str):
        return cls(peer_id, Ed25519PrivateKey.generate())
    @classmethod
    def from_private_bytes(cls, peer_id: str, raw: bytes):
        return cls(peer_id, Ed25519PrivateKey.from_private_bytes(raw))
    def private_bytes(self):
        return self._key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    def public_key_b64(self):
        raw = self._key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return base64.b64encode(raw).decode("ascii")
    def sign(self, value: Any):
        return base64.b64encode(self._key.sign(canonical(value))).decode("ascii")

class OracleStore:
    """Persistent canonical peer, federation, authority, assertion and lifecycle store."""
    def __init__(self, path="venice-oracle.sqlite", local_peer_id=None, owner_principal_id=None):
        if not local_peer_id: raise FederationError("local_peer_id is required to bind this database to one node identity")
        if not owner_principal_id: raise FederationError("owner_principal_id is required for local authority bootstrap")
        self.local_peer_id = local_peer_id
        self.owner_principal_id = owner_principal_id
        self.path = str(path)
        if self.path != ":memory:": Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS peers(peer_id TEXT PRIMARY KEY,public_key TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','active','revoked')),created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS federations(federation_id TEXT PRIMARY KEY,label TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('active','suspended','closed')),created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS memberships(federation_id TEXT NOT NULL REFERENCES federations(federation_id),peer_id TEXT NOT NULL REFERENCES peers(peer_id),status TEXT NOT NULL CHECK(status IN ('pending','active','revoked')),joined_at TEXT NOT NULL,PRIMARY KEY(federation_id,peer_id));
        CREATE TABLE IF NOT EXISTS authority_grants(grant_id TEXT PRIMARY KEY,principal_id TEXT NOT NULL,action TEXT NOT NULL,resource_type TEXT NOT NULL,resource_id TEXT NOT NULL,issuer_id TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('active','revoked','expired')),not_before TEXT NOT NULL,expires_at TEXT NOT NULL,created_at TEXT NOT NULL,revoked_at TEXT,grant_json TEXT);
        CREATE INDEX IF NOT EXISTS idx_grants_check ON authority_grants(principal_id,action,resource_type,resource_id,status);
        CREATE TABLE IF NOT EXISTS assertions(seq INTEGER PRIMARY KEY AUTOINCREMENT,assertion_id TEXT NOT NULL UNIQUE,namespace TEXT NOT NULL,graph_id TEXT NOT NULL,subject TEXT NOT NULL,predicate TEXT NOT NULL,object_json TEXT NOT NULL,object_key TEXT NOT NULL,provenance_json TEXT NOT NULL,origin_peer TEXT NOT NULL,origin_signature TEXT,content_digest TEXT NOT NULL,created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_assertion_subject ON assertions(namespace,graph_id,subject,seq);
        CREATE INDEX IF NOT EXISTS idx_assertion_reverse ON assertions(namespace,graph_id,object_key,seq);
        CREATE INDEX IF NOT EXISTS idx_assertion_predicate ON assertions(namespace,graph_id,predicate,seq);
        CREATE TABLE IF NOT EXISTS lifecycle_events(seq INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT NOT NULL UNIQUE,event_type TEXT NOT NULL,subject_id TEXT NOT NULL,payload_json TEXT NOT NULL,recorded_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sync_receipts(peer_id TEXT NOT NULL,namespace TEXT NOT NULL,assertion_id TEXT NOT NULL,received_at TEXT NOT NULL,PRIMARY KEY(peer_id,namespace,assertion_id));
        """)
        columns={row["name"] for row in self.db.execute("PRAGMA table_info(assertions)").fetchall()}
        if "origin_signature" not in columns:
            self.db.execute("ALTER TABLE assertions ADD COLUMN origin_signature TEXT")
        grant_columns={row["name"] for row in self.db.execute("PRAGMA table_info(authority_grants)").fetchall()}
        if "grant_json" not in grant_columns:
            self.db.execute("ALTER TABLE authority_grants ADD COLUMN grant_json TEXT")
        self.db.commit()
    def close(self): self.db.close()
    def _require_local_peer_active(self):
        row=self.db.execute("SELECT status FROM peers WHERE peer_id=?",(self.local_peer_id,)).fetchone()
        if not row or row["status"] != "active":
            raise FederationError("local Oracle peer identity is not active")
    def _event(self, kind, subject, payload, actor="local-runtime", scope=None, grant_id=None):
        recorded = utc_now()
        event_id = digest({"event_type":kind,"subject_id":subject,"payload":payload})
        event = {
            "schema_version": "0.1", "event_id": event_id, "event_type": kind,
            "occurred_at": recorded, "recorded_at": recorded,
            "subject": {"kind": kind.split(".", 1)[0], "id": subject},
            "actor": {"principal": actor, "principal_type": "unknown", "human_operator": None},
            "authority": {"basis": "scoped_grant" if grant_id else "runtime_observation",
                          "scope": scope or subject, "decision_ref": None,
                          "grant_id": grant_id, "policy_id": "oracle-authority-grants", "policy_version": "0.1"},
            "decision_ref": None,
            "source": {"system": "venice-oracle-runtime", "event_id": event_id},
            "evidence": [],
            "outcome": {"state": kind, "verification": "source_reported", "details": "Runtime lifecycle record; not an independent truth or authorization claim."},
            "review": {"status": "not_required", "reviewer": None, "reviewed_commit": None, "evidence_ref": None},
            "deployment": {"status": "not_deployed", "environment": None, "evidence_ref": None},
            "correlation": {"command_id": None, "causation_id": None, "correlation_id": event_id}
        }
        self.db.execute("INSERT OR IGNORE INTO lifecycle_events(event_id,event_type,subject_id,payload_json,recorded_at) VALUES(?,?,?,?,?)",
            (event_id,kind,subject,canonical(event).decode(),recorded))
    def register_peer(self, peer_id, public_key_b64):
        try: Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64,validate=True))
        except Exception as exc: raise FederationError("invalid Ed25519 public key") from exc
        old=self.db.execute("SELECT public_key FROM peers WHERE peer_id=?",(peer_id,)).fetchone()
        if old:
            if old["public_key"] != public_key_b64: raise FederationError("key rotation requires explicit reviewed procedure")
            return
        with self.db:
            now=utc_now()
            self.db.execute("INSERT INTO peers VALUES(?,?,?,?,?)",(peer_id,public_key_b64,"pending",now,now))
            self._event("peer.registered",peer_id,{"status":"pending","key_fingerprint":digest(public_key_b64)})
    def approve_peer(self, peer_id):
        with self.db:
            cur=self.db.execute("UPDATE peers SET status='active',updated_at=? WHERE peer_id=? AND status='pending'",(utc_now(),peer_id))
            if cur.rowcount!=1: raise FederationError("only a pending peer can be approved")
            self._event("peer.approved",peer_id,{"status":"active"})
    def revoke_peer(self, peer_id, reason):
        with self.db:
            cur=self.db.execute("UPDATE peers SET status='revoked',updated_at=? WHERE peer_id=? AND status!='revoked'",(utc_now(),peer_id))
            if cur.rowcount!=1: raise FederationError("unknown or already revoked peer")
            self.db.execute("UPDATE memberships SET status='revoked' WHERE peer_id=?",(peer_id,))
            self._event("peer.revoked",peer_id,{"reason":reason})
    def create_federation(self, federation_id, label):
        with self.db:
            self.db.execute("INSERT INTO federations VALUES(?,?,?,?)",(federation_id,label,"active",utc_now()))
            self._event("federation.created",federation_id,{"label":label})
    def set_membership(self, federation_id, peer_id, status="active"):
        peer=self.db.execute("SELECT status FROM peers WHERE peer_id=?",(peer_id,)).fetchone()
        fed=self.db.execute("SELECT status FROM federations WHERE federation_id=?",(federation_id,)).fetchone()
        if status not in ("pending","active","revoked") or not peer or peer["status"]!="active" or not fed or fed["status"]!="active":
            raise FederationError("active peer/federation and valid membership status required")
        with self.db:
            self.db.execute("INSERT INTO memberships VALUES(?,?,?,?) ON CONFLICT(federation_id,peer_id) DO UPDATE SET status=excluded.status",
                (federation_id,peer_id,status,utc_now()))
            self._event("federation.membership_changed",peer_id,{"federation_id":federation_id,"status":status})
    def grant_authority(self, grant_id, principal_id, action, resource_type, resource_id, issuer_id, expires_at, not_before=None, principal_type="service", authority_evidence=None, evidence=None):
        if not all((grant_id,principal_id,action,resource_type,resource_id,issuer_id,expires_at)):
            raise FederationError("all grant fields required")
        if issuer_id != self.owner_principal_id:
            raise FederationError("only the configured local owner principal may bootstrap grants")
        if not authority_evidence or not evidence:
            raise FederationError("issuer authority evidence and grant evidence are required")
        start=not_before or utc_now()
        try:
            a=datetime.fromisoformat(start.replace("Z","+00:00"))
            b=datetime.fromisoformat(expires_at.replace("Z","+00:00"))
            if a.tzinfo is None or b.tzinfo is None or b<=a: raise ValueError()
        except ValueError as exc:
            raise FederationError("grant timestamps must be timezone-aware and expiry later than start") from exc
        grant_record={"schema_version":"0.1","authority_id":grant_id,
          "principal":{"id":principal_id,"type":principal_type},
          "issuer":{"principal_id":issuer_id,"authority_evidence":authority_evidence},
          "resource_scope":[{"resource_type":resource_type,"resource_id":resource_id}],
          "allowed_actions":[action],"denied_actions":[],"conditions":[],
          "validity":{"not_before":start,"expires_at":expires_at},
          "delegation":{"permitted":False,"max_depth":0},"status":"active",
          "evidence":evidence,"revocation_ref":None}
        try:
            from jsonschema import validate
            schema_path=Path(__file__).resolve().parents[1]/"schemas"/"authority-grant.schema.json"
            validate(grant_record,json.loads(schema_path.read_text(encoding="utf-8")))
        except Exception as exc:
            raise FederationError("authority grant failed JSON Schema validation") from exc
        with self.db:
            self.db.execute("""INSERT INTO authority_grants
              (grant_id,principal_id,action,resource_type,resource_id,issuer_id,status,not_before,expires_at,created_at,revoked_at,grant_json)
              VALUES(?,?,?,?,?,?,?,?,?,?,NULL,?)""",
              (grant_id,principal_id,action,resource_type,resource_id,issuer_id,"active",start,expires_at,utc_now(),canonical(grant_record).decode()))
            self._event("authority.granted",grant_id,{"principal_id":principal_id,"action":action,
              "resource_type":resource_type,"resource_id":resource_id,"issuer_id":issuer_id,
              "expires_at":expires_at,"grant_digest":digest(grant_record)},
              actor=issuer_id,scope=resource_id,grant_id=grant_id)
    def revoke_authority(self, grant_id, issuer_id, reason):
        if issuer_id != self.owner_principal_id:
            raise FederationError("only the configured local owner principal may revoke grants")
        with self.db:
            row=self.db.execute("SELECT grant_json FROM authority_grants WHERE grant_id=? AND issuer_id=? AND status='active'",(grant_id,issuer_id)).fetchone()
            if not row: raise FederationError("active grant from this local owner was not found")
            self.db.execute("UPDATE authority_grants SET status='revoked',revoked_at=? WHERE grant_id=?",(utc_now(),grant_id))
            if row["grant_json"]:
                record=json.loads(row["grant_json"])
                record["status"]="revoked"
                record["revocation_ref"]="urn:venice:oracle:revocation:"+digest({"grant_id":grant_id,"reason":reason})
                self.db.execute("UPDATE authority_grants SET grant_json=? WHERE grant_id=?",(canonical(record).decode(),grant_id))
            self._event("authority.revoked",grant_id,{"issuer_id":issuer_id,"reason":reason},
                actor=issuer_id,scope=grant_id,grant_id=grant_id)
    def _matching_grant(self, principal_id, action, namespace, now=None):
        instant=datetime.fromisoformat((now or utc_now()).replace("Z","+00:00"))
        rows=self.db.execute("""SELECT * FROM authority_grants WHERE principal_id=? AND action=?
          AND resource_type='namespace' AND resource_id=? AND status='active'""",
          (principal_id,action,namespace)).fetchall()
        for row in rows:
            try:
                start=datetime.fromisoformat(row["not_before"].replace("Z","+00:00"))
                end=datetime.fromisoformat(row["expires_at"].replace("Z","+00:00"))
                if start.tzinfo is not None and end.tzinfo is not None and start <= instant < end:
                    return row
            except ValueError:
                continue
        return None
    def authorize(self, principal_id, action, namespace, now=None):
        return self._matching_grant(principal_id,action,namespace,now) is not None
    def append_assertion(self, *, identity, principal_id, namespace, graph_id, subject, predicate, object_term, provenance, assertion_id=None):
        grant=self._matching_grant(principal_id,"assertion.append",namespace)
        if not grant: raise FederationError("authority denied: assertion.append")
        if not isinstance(identity,Identity) or identity.peer_id != self.local_peer_id: raise FederationError("assertion signer must be this Oracle node identity")
        self._require_local_peer_active()
        if not all(isinstance(x,str) and x for x in (namespace,graph_id,subject,predicate)): raise FederationError("namespace, graph, subject and predicate required")
        if not isinstance(object_term,dict) or object_term.get("kind") not in ("iri","literal") or "value" not in object_term: raise FederationError("object must be a typed IRI or literal")
        if not isinstance(provenance,dict) or not provenance.get("source"): raise FederationError("provenance.source required")
        record={"namespace":namespace,"graph_id":graph_id,"subject":subject,"predicate":predicate,"object":object_term,"provenance":provenance,"origin_peer":identity.peer_id}
        content_digest=digest(record); origin_signature=identity.sign(record); identifier=assertion_id or "urn:venice:oracle:assertion:"+content_digest
        with self.db:
            old=self.db.execute("SELECT content_digest FROM assertions WHERE assertion_id=?",(identifier,)).fetchone()
            if old:
                if old["content_digest"]!=content_digest: raise FederationError("assertion ID collision")
                return identifier
            now=utc_now(); obj=canonical(object_term).decode()
            self.db.execute("INSERT INTO assertions(assertion_id,namespace,graph_id,subject,predicate,object_json,object_key,provenance_json,origin_peer,origin_signature,content_digest,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (identifier,namespace,graph_id,subject,predicate,obj,obj,canonical(provenance).decode(),identity.peer_id,origin_signature,content_digest,now))
            self._event("assertion.appended",identifier,{"namespace":namespace,"digest":content_digest,"origin_peer":principal_id},actor=principal_id,scope=namespace,grant_id=grant["grant_id"])
        return identifier
    @staticmethod
    def _row(row):
        return {"assertion_id":row["assertion_id"],"namespace":row["namespace"],"graph_id":row["graph_id"],"subject":row["subject"],"predicate":row["predicate"],"object":json.loads(row["object_json"]),"provenance":json.loads(row["provenance_json"]),"origin_peer":row["origin_peer"],"origin_signature":row["origin_signature"],"content_digest":row["content_digest"],"created_at":row["created_at"]}
    def reverse_lookup(self, namespace, object_term, graph_id=None, limit=100):
        if not 1<=limit<=500: raise FederationError("limit must be 1..500")
        sql="SELECT * FROM assertions WHERE namespace=? AND object_key=?"; args=[namespace,canonical(object_term).decode()]
        if graph_id is not None: sql+=" AND graph_id=?"; args.append(graph_id)
        sql+=" ORDER BY seq DESC LIMIT ?"; args.append(limit)
        return [self._row(x) for x in self.db.execute(sql,args).fetchall()]
    def list_assertions(self, namespace, limit=100):
        if not 1<=limit<=500: raise FederationError("limit must be 1..500")
        return [self._row(x) for x in self.db.execute("SELECT * FROM assertions WHERE namespace=? ORDER BY seq LIMIT ?",(namespace,limit)).fetchall()]
    def export_bundle(self, identity, target_peer, namespace, federation_id, after_seq=0, limit=250):
        if identity.peer_id != self.local_peer_id: raise FederationError("signing identity does not match this Oracle node")
        self._require_local_peer_active()
        for member in (identity.peer_id, target_peer):
            row=self.db.execute("SELECT status FROM memberships WHERE federation_id=? AND peer_id=?",(federation_id,member)).fetchone()
            if not row or row["status"] != "active": raise FederationError("both peers must be active members of the federation")
        grant=self._matching_grant(identity.peer_id,"federation.export",namespace)
        if not grant: raise FederationError("local peer has no namespace export grant")
        if after_seq<0 or not 1<=limit<=500: raise FederationError("invalid sync cursor or batch limit")
        rows=self.db.execute("SELECT * FROM assertions WHERE namespace=? AND seq>? ORDER BY seq LIMIT ?",(namespace,after_seq,limit)).fetchall()
        bundle={"schema_version":"oracle-federation-bundle/0.1","sender_peer":identity.peer_id,"target_peer":target_peer,"federation_id":federation_id,"namespace":namespace,"items":[self._row(x) for x in rows],"created_at":utc_now()}
        with self.db:
            self._event("federation.bundle.exported",identity.peer_id,{"target_peer":target_peer,"namespace":namespace,"item_count":len(rows)},actor=identity.peer_id,scope=namespace,grant_id=grant["grant_id"])
        return bundle,identity.sign(bundle)
    def import_bundle(self, bundle, signature_b64):
        if not isinstance(bundle,dict) or bundle.get("schema_version")!="oracle-federation-bundle/0.1": raise FederationError("unsupported bundle schema")
        sender=bundle.get("sender_peer")
        if bundle.get("target_peer") != self.local_peer_id: raise FederationError("bundle is addressed to a different Oracle node")
        federation_id=bundle.get("federation_id")
        member=self.db.execute("SELECT status FROM memberships WHERE federation_id=? AND peer_id=?",(federation_id,sender)).fetchone()
        local_member=self.db.execute("SELECT status FROM memberships WHERE federation_id=? AND peer_id=?",(federation_id,self.local_peer_id)).fetchone()
        if not member or member["status"] != "active" or not local_member or local_member["status"] != "active":
            raise FederationError("sender and receiver must be active members of this federation")
        peer=self.db.execute("SELECT public_key,status FROM peers WHERE peer_id=?",(sender,)).fetchone()
        if not peer or peer["status"]!="active": raise FederationError("sender is not trusted and active")
        try:
            key=Ed25519PublicKey.from_public_bytes(base64.b64decode(peer["public_key"],validate=True))
            key.verify(base64.b64decode(signature_b64,validate=True),canonical(bundle))
        except (ValueError,InvalidSignature) as exc: raise FederationError("bundle signature verification failed") from exc
        namespace=bundle.get("namespace")
        if not isinstance(namespace,str): raise FederationError("bundle namespace is invalid")
        grant=self._matching_grant(sender,"federation.import",namespace)
        if not grant: raise FederationError("authority denied: federation.import")
        items=bundle.get("items")
        if not isinstance(items,list) or len(items)>500: raise FederationError("invalid bundle item list")
        imported=0
        with self.db:
            for item in items:
                if not isinstance(item,dict) or item.get("namespace")!=namespace: raise FederationError("out-of-scope assertion")
                obj=item["object"]
                record={"namespace":item["namespace"],"graph_id":item["graph_id"],"subject":item["subject"],"predicate":item["predicate"],"object":obj,"provenance":item["provenance"],"origin_peer":item["origin_peer"]}
                if digest(record)!=item.get("content_digest"): raise FederationError("assertion digest mismatch")
                origin=item.get("origin_peer")
                origin_record=self.db.execute("SELECT public_key,status FROM peers WHERE peer_id=?",(origin,)).fetchone()
                if not origin_record or origin_record["status"]!="active": raise FederationError("assertion origin identity is not trusted and active")
                try:
                    origin_key=Ed25519PublicKey.from_public_bytes(base64.b64decode(origin_record["public_key"],validate=True))
                    origin_key.verify(base64.b64decode(item["origin_signature"],validate=True),canonical(record))
                except (ValueError,InvalidSignature,KeyError) as exc:
                    raise FederationError("origin assertion signature verification failed") from exc
                old=self.db.execute("SELECT content_digest FROM assertions WHERE assertion_id=?",(item["assertion_id"],)).fetchone()
                if old:
                    if old["content_digest"]!=item["content_digest"]: raise FederationError("replication ID collision")
                    continue
                obj_json=canonical(obj).decode()
                self.db.execute("INSERT INTO assertions(assertion_id,namespace,graph_id,subject,predicate,object_json,object_key,provenance_json,origin_peer,origin_signature,content_digest,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (item["assertion_id"],namespace,item["graph_id"],item["subject"],item["predicate"],obj_json,obj_json,canonical(item["provenance"]).decode(),item["origin_peer"],item["origin_signature"],item["content_digest"],item["created_at"]))
                self.db.execute("INSERT OR IGNORE INTO sync_receipts VALUES(?,?,?,?)",(sender,namespace,item["assertion_id"],utc_now()))
                self._event("assertion.replicated",item["assertion_id"],{"sender_peer":sender,"namespace":namespace},actor=sender,scope=namespace,grant_id=grant["grant_id"])
                imported+=1
        return imported
    def status(self):
        tables=("peers","federations","memberships","authority_grants","assertions","lifecycle_events","sync_receipts")
        counts={t:self.db.execute("SELECT COUNT(*) FROM "+t).fetchone()[0] for t in tables}
        peers=[dict(x) for x in self.db.execute("SELECT peer_id,status,updated_at FROM peers ORDER BY peer_id")]
        federations=[dict(x) for x in self.db.execute("SELECT federation_id,label,status,created_at FROM federations ORDER BY federation_id")]
        memberships=[dict(x) for x in self.db.execute("SELECT federation_id,peer_id,status,joined_at FROM memberships ORDER BY federation_id,peer_id")]
        grants=[dict(x) for x in self.db.execute("SELECT grant_id,principal_id,action,resource_id,status,expires_at FROM authority_grants ORDER BY grant_id")]
        sync=[dict(x) for x in self.db.execute("""SELECT peer_id,namespace,COUNT(*) AS records_received,MAX(received_at) AS last_received_at
          FROM sync_receipts GROUP BY peer_id,namespace ORDER BY peer_id,namespace""")]
        events=[dict(x) for x in self.db.execute("SELECT event_id,event_type,subject_id,recorded_at FROM lifecycle_events ORDER BY seq DESC LIMIT 20")]
        return {"counts":counts,"peers":peers,"federations":federations,"memberships":memberships,
                "authority_grants":grants,"sync_status":sync,"latest_events":events}
