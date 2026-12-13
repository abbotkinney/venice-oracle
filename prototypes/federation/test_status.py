import io
import json
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from prototypes.oracle_store.store import OracleAssertionStore
from prototypes.oracle_store.authority import OracleAuthorityRegistry
from prototypes.federation.runtime import FederationNode, public_key_b64
from prototypes.federation.status import create_status_app, status_snapshot


class OracleStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "oracle.sqlite3"
        self.store = OracleAssertionStore(self.path)
        self.authority = OracleAuthorityRegistry(self.store, owner_principal_id="owner:local")
        local_key = Ed25519PrivateKey.generate()
        remote_key = Ed25519PrivateKey.generate()
        self.node = FederationNode(
            self.store, peer_id="oracle-local", key_id="key-local", private_key=local_key,
            owned_namespaces=["urn:ns:local"],
            trusted_peers={"oracle-remote": {
                "key_id": "key-remote", "public_key": public_key_b64(remote_key.public_key()),
                "namespaces": ["urn:ns:local"], "revoke_namespaces": [],
            }},
            authority=self.authority,
        )

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def request(self, path, *, remote="127.0.0.1", method="GET"):
        app = create_status_app(self.path)
        captured = {}
        body = b"".join(app({
            "REQUEST_METHOD": method, "PATH_INFO": path, "REMOTE_ADDR": remote,
        }, lambda status, headers: captured.update(status=status, headers=dict(headers))))
        return captured["status"], body, captured["headers"]

    def test_dashboard_and_status_are_loopback_only(self):
        status, body, headers = self.request("/")
        self.assertEqual(status, "200 OK")
        self.assertIn(b"Venice Oracle", body)
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        status, project_body, _ = self.request("/project-status.json")
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(project_body)["milestone"], "0.4 Federation Foundation")
        status, body, _ = self.request("/v1/status")
        self.assertEqual(status, "200 OK")
        data = json.loads(body)
        self.assertEqual(data["local_identity"]["peer_id"], "oracle-local")
        self.assertEqual(data["counts"]["federations"], 1)
        self.assertEqual(data["counts"]["memberships"], 2)
        self.assertEqual(data["peers"][0]["peer_id"], "oracle-remote")
        self.assertEqual(data["sync_status"][0]["known"], False)

    def test_non_loopback_status_is_denied(self):
        status, body, _ = self.request("/v1/status", remote="203.0.113.10")
        self.assertEqual(status, "403 Forbidden")
        self.assertEqual(json.loads(body)["error"], "loopback_only")

    def test_status_service_is_read_only(self):
        before = status_snapshot(self.path)["counts"]["peers"]
        status, body, _ = self.request("/v1/status", method="POST")
        self.assertEqual(status, "405 Method Not Allowed")
        self.assertEqual(status_snapshot(self.path)["counts"]["peers"], before)

    def test_health_check(self):
        status, body, _ = self.request("/healthz")
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(body)["mode"], "read-only")


if __name__ == "__main__":
    unittest.main()
