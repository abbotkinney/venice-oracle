import tempfile
import unittest
from pathlib import Path

from store import OracleAssertionStore
from authority import AuthorityError, OracleAuthorityRegistry


class OracleAuthorityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "oracle.sqlite3"
        self.store = OracleAssertionStore(self.path)
        self.authority = OracleAuthorityRegistry(self.store, owner_principal_id="owner:local")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def grant(self, expires_at="2099-01-01T00:00:00Z"):
        return self.authority.grant(
            grant_id="grant-a", principal_id="peer:a", action="federation.import",
            resource_type="namespace", resource_id="urn:ns:public",
            issuer_id="owner:local", expires_at=expires_at,
            authority_evidence=["owner approval fixture"], evidence=["test evidence"],
        )

    def test_owner_issues_schema_validated_persistent_grant_and_event(self):
        record = self.grant()
        self.assertEqual(record["status"], "active")
        self.assertTrue(self.authority.authorize(
            "peer:a", "federation.import", "namespace", "urn:ns:public",
        ))
        self.assertEqual(self.authority.recent_events(1)[0]["event_type"], "authority.granted")

    def test_non_owner_cannot_issue_or_revoke(self):
        with self.assertRaises(AuthorityError):
            self.authority.grant(
                grant_id="bad", principal_id="peer:a", action="federation.import",
                resource_type="namespace", resource_id="urn:ns:public",
                issuer_id="peer:a", expires_at="2099-01-01T00:00:00Z",
                authority_evidence=["fake"], evidence=["fake"],
            )
        self.grant()
        with self.assertRaises(AuthorityError):
            self.authority.revoke("grant-a", issuer_id="peer:a", reason="unauthorized")

    def test_expired_grant_denies(self):
        self.authority.grant(
            grant_id="grant-a", principal_id="peer:a", action="federation.import",
            resource_type="namespace", resource_id="urn:ns:public", issuer_id="owner:local",
            not_before="2025-01-01T00:00:00Z", expires_at="2026-01-01T00:00:00Z",
            authority_evidence=["owner approval fixture"], evidence=["test evidence"],
        )
        self.assertFalse(self.authority.authorize(
            "peer:a", "federation.import", "namespace", "urn:ns:public",
            now="2026-12-11T00:00:00Z",
        ))
        row = self.store.db.execute("SELECT status FROM authority_grants WHERE grant_id='grant-a'").fetchone()
        self.assertEqual(row["status"], "active")
        self.assertEqual(self.authority.expire_due(now="2026-12-11T00:00:00Z"), 1)
        row = self.store.db.execute("SELECT status FROM authority_grants WHERE grant_id='grant-a'").fetchone()
        self.assertEqual(row["status"], "expired")
        self.assertEqual(self.authority.recent_events(1)[0]["event_type"], "authority.expired")

    def test_revocation_persists_and_is_audited(self):
        self.grant()
        revoked = self.authority.revoke("grant-a", issuer_id="owner:local", reason="scope withdrawn")
        self.assertEqual(revoked["status"], "revoked")
        self.assertTrue(revoked["revocation_ref"])
        self.assertFalse(self.authority.authorize(
            "peer:a", "federation.import", "namespace", "urn:ns:public",
            now="2026-12-11T00:00:00Z",
        ))
        self.assertEqual(self.authority.recent_events(1)[0]["event_type"], "authority.revoked")

    def test_grant_scope_is_immutable_and_grants_cannot_be_deleted(self):
        self.grant()
        with self.assertRaises(Exception):
            self.store.db.execute("UPDATE authority_grants SET resource_id='urn:ns:other' WHERE grant_id='grant-a'")
            self.store.db.commit()
        with self.assertRaises(Exception):
            self.store.db.execute("DELETE FROM authority_grants WHERE grant_id='grant-a'")
            self.store.db.commit()

    def test_historical_grant_receipt_checks_exact_scope_and_revocation_time(self):
        self.authority.grant(
            grant_id="history-grant", principal_id="peer:a", action="assertion.revoke",
            resource_type="namespace", resource_id="urn:ns:public", issuer_id="owner:local",
            not_before="2025-01-01T00:00:00Z", expires_at="2099-01-01T00:00:00Z",
            authority_evidence=["owner approval"], evidence=["historical grant test"],
        )
        self.assertTrue(self.authority.verify_historical_grant(
            "history-grant", "peer:a", {"assertion.revoke"}, "namespace",
            "urn:ns:public", "2026-01-01T00:00:00Z",
        ))
        self.assertFalse(self.authority.verify_historical_grant(
            "history-grant", "peer:b", {"assertion.revoke"}, "namespace",
            "urn:ns:public", "2026-01-01T00:00:00Z",
        ))
        self.authority.revoke("history-grant", issuer_id="owner:local", reason="scope withdrawn")
        self.assertFalse(self.authority.verify_historical_grant(
            "history-grant", "peer:a", {"assertion.revoke"}, "namespace",
            "urn:ns:public", "2098-01-01T00:00:00Z",
        ))

    def test_revoked_grant_cannot_be_reactivated(self):
        self.grant()
        self.authority.revoke("grant-a", issuer_id="owner:local", reason="test")
        with self.assertRaises(Exception):
            self.store.db.execute("UPDATE authority_grants SET status='active' WHERE grant_id='grant-a'")
            self.store.db.commit()

    def test_event_history_is_append_only(self):
        self.grant()
        with self.assertRaises(Exception):
            self.store.db.execute("DELETE FROM governance_events")
            self.store.db.commit()


if __name__ == "__main__":
    unittest.main()
