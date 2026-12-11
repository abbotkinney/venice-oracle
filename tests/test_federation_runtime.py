import json
import tempfile
import unittest
from pathlib import Path
from venice_oracle import FederationError, Identity, OracleStore

class FederationRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a_id, self.b_id = Identity.generate("peer:a"), Identity.generate("peer:b")
        self.a = OracleStore(Path(self.tmp.name) / "a.sqlite", local_peer_id="peer:a", owner_principal_id="owner:a")
        self.b = OracleStore(Path(self.tmp.name) / "b.sqlite", local_peer_id="peer:b", owner_principal_id="owner:b")
        self.a.register_peer("peer:a", self.a_id.public_key_b64())
        self.a.register_peer("peer:b", self.b_id.public_key_b64())
        self.b.register_peer("peer:a", self.a_id.public_key_b64())
        self.b.register_peer("peer:b", self.b_id.public_key_b64())
        self.a.approve_peer("peer:a"); self.a.approve_peer("peer:b")
        self.b.approve_peer("peer:a"); self.b.approve_peer("peer:b")
        self.a.create_federation("fed:venice", "Venice federation")
        self.b.create_federation("fed:venice", "Venice federation")
        self.a.set_membership("fed:venice", "peer:a"); self.a.set_membership("fed:venice", "peer:b")
        self.b.set_membership("fed:venice", "peer:a"); self.b.set_membership("fed:venice", "peer:b")
        self.a.grant_authority("a-write", "peer:a", "assertion.append", "namespace", "venice:public", "owner:a", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])
        self.b.grant_authority("b-write", "peer:a", "assertion.append", "namespace", "venice:public", "owner:b", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])
        self.a.grant_authority("a-export", "peer:a", "federation.export", "namespace", "venice:public", "owner:a", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])
        self.a.grant_authority("a-import-b", "peer:b", "federation.import", "namespace", "venice:public", "owner:a", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])
        self.b.grant_authority("b-export", "peer:b", "federation.export", "namespace", "venice:public", "owner:b", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])
        self.b.grant_authority("b-import-a", "peer:a", "federation.import", "namespace", "venice:public", "owner:b", "2099-01-01T00:00:00Z", authority_evidence=["synthetic owner approval fixture"], evidence=["unit test evidence"])

    def tearDown(self):
        self.a.close(); self.b.close(); self.tmp.cleanup()

    def test_persistence_and_reverse_relationship_index(self):
        aid = self.a.append_assertion(identity=self.a_id, principal_id="peer:a", namespace="venice:public", graph_id="g",
            subject="peer:a", predicate="peer:provides", object_term={"kind":"iri","value":"service:voice"},
            provenance={"source":"owner-record","evidence":"test"})
        self.assertEqual(self.a.reverse_lookup("venice:public", {"kind":"iri","value":"service:voice"})[0]["assertion_id"], aid)
        event = self.a.db.execute("SELECT payload_json FROM lifecycle_events WHERE event_type='assertion.appended'").fetchone()
        import json
        envelope = json.loads(event["payload_json"])
        self.assertEqual(envelope["authority"]["grant_id"], "a-write")
        self.assertEqual(envelope["authority"]["basis"], "scoped_grant")
        self.a.close(); self.a = OracleStore(Path(self.tmp.name) / "a.sqlite", local_peer_id="peer:a", owner_principal_id="owner:a")
        self.assertEqual(len(self.a.list_assertions("venice:public")), 1)

    def test_two_node_signed_replication_and_idempotent_replay(self):
        self.a.append_assertion(identity=self.a_id, principal_id="peer:a", namespace="venice:public", graph_id="g",
            subject="peer:a", predicate="peer:knows", object_term={"kind":"iri","value":"peer:b"},
            provenance={"source":"owner-record","evidence":"test"})
        bundle, signature = self.a.export_bundle(self.a_id, "peer:b", "venice:public", "fed:venice")
        export_event = self.a.db.execute("SELECT payload_json FROM lifecycle_events WHERE event_type='federation.bundle.exported'").fetchone()
        self.assertIsNotNone(export_event)
        self.assertEqual(json.loads(export_event["payload_json"])["authority"]["grant_id"], "a-export")
        self.assertEqual(self.b.import_bundle(bundle, signature), 1)
        self.assertEqual(self.b.import_bundle(bundle, signature), 0)
        self.assertEqual(len(self.b.reverse_lookup("venice:public", {"kind":"iri","value":"peer:b"})), 1)
        sync = self.b.status()["sync_status"]
        self.assertEqual(sync[0]["records_received"], 1)
        self.assertEqual(sync[0]["peer_id"], "peer:a")

    def test_tampered_bundle_fails_signature(self):
        bundle, signature = self.a.export_bundle(self.a_id, "peer:b", "venice:public", "fed:venice")
        bundle["namespace"] = "venice:private"
        with self.assertRaises(FederationError): self.b.import_bundle(bundle, signature)

    def test_revoked_peer_cannot_import(self):
        bundle, signature = self.b.export_bundle(self.b_id, "peer:a", "venice:public", "fed:venice")
        self.a.revoke_peer("peer:b", "test")
        with self.assertRaises(FederationError): self.a.import_bundle(bundle, signature)

    def test_revoked_and_wrong_namespace_grants_deny(self):
        self.a.revoke_authority("a-export", "owner:a", "test")
        import json
        grant_row = self.a.db.execute("SELECT grant_json FROM authority_grants WHERE grant_id='a-export'").fetchone()
        grant_record = json.loads(grant_row["grant_json"])
        self.assertEqual(grant_record["status"], "revoked")
        self.assertTrue(grant_record["revocation_ref"])
        with self.assertRaises(FederationError): self.a.export_bundle(self.a_id, "peer:b", "venice:public", "fed:venice")
        self.assertFalse(self.a.authorize("peer:b", "federation.import", "venice:private"))



    def test_revoked_local_peer_cannot_append_or_export(self):
        self.a.revoke_peer("peer:a", "local identity disabled")
        with self.assertRaises(FederationError):
            self.a.append_assertion(identity=self.a_id, principal_id="peer:a", namespace="venice:public",
                graph_id="g", subject="peer:a", predicate="peer:status",
                object_term={"kind":"literal","value":"active"},
                provenance={"source":"test","evidence":"test"})
        with self.assertRaises(FederationError):
            self.a.export_bundle(self.a_id, "peer:b", "venice:public", "fed:venice")

    def test_non_owner_cannot_issue_or_revoke_authority(self):
        with self.assertRaises(FederationError):
            self.a.grant_authority("bad-grant", "peer:a", "assertion.append", "namespace",
                "venice:public", "not-owner", "2099-01-01T00:00:00Z",
                authority_evidence=["fake"], evidence=["fake"])
        with self.assertRaises(FederationError):
            self.a.revoke_authority("a-write", "not-owner", "unauthorized")

    def test_peer_key_change_requires_explicit_rotation(self):
        with self.assertRaises(FederationError):
            self.a.register_peer("peer:b", Identity.generate("peer:b").public_key_b64())

    def test_runtime_events_match_governance_event_schema(self):
        import json
        from jsonschema import validate
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "governance-event.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.a.create_federation("fed:extra", "Extra")
        rows = self.a.db.execute("SELECT payload_json FROM lifecycle_events ORDER BY seq").fetchall()
        events = [json.loads(row["payload_json"]) for row in rows]
        for event in events:
            validate(event, schema)
        self.assertIn("federation.created", [event["event_type"] for event in events])
        self.assertTrue(all(event["decision_ref"] is None for event in events))
        self.assertTrue(all(event["deployment"]["status"] == "not_deployed" for event in events))
        grant_schema = json.loads((Path(__file__).resolve().parents[1] / "schemas" / "authority-grant.schema.json").read_text(encoding="utf-8"))
        grant_rows = self.a.db.execute("SELECT grant_json FROM authority_grants").fetchall()
        for row in grant_rows:
            validate(json.loads(row["grant_json"]), grant_schema)

    def test_loopback_status_api_is_read_only(self):
        import json
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.request import urlopen, Request
        from urllib.error import HTTPError
        from venice_oracle.server import make_handler, validate_bind_host
        validate_bind_host("127.0.0.1")
        with self.assertRaises(ValueError):
            validate_bind_host("0.0.0.0")
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.a))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}/v1/status", timeout=3) as response:
                payload = json.loads(response.read())
            self.assertIn("peers", payload)
            request = Request(f"http://127.0.0.1:{server.server_port}/v1/status", method="POST")
            with self.assertRaises(HTTPError) as error:
                urlopen(request, timeout=3)
            self.assertEqual(error.exception.code, 405)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

if __name__ == "__main__":
    unittest.main()
