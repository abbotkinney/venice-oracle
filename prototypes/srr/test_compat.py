import tempfile
import unittest
from pathlib import Path

from prototypes.oracle_store.store import OracleAssertionStore
from prototypes.oracle_store.authority import OracleAuthorityRegistry
from prototypes.srr.compat import SrrAssertion, SrrCompatibilityAdapter, SrrCompatibilityError, SrrTerm


def iri(value):
    return SrrTerm("iri", value)


def lit(value, datatype=None):
    return SrrTerm("literal", value, datatype=datatype)


class CanonicalSrrAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "oracle.sqlite3"
        self.store = OracleAssertionStore(self.path)
        self.authority = OracleAuthorityRegistry(self.store, owner_principal_id="owner:local")
        for namespace in ("urn:ns:a", "urn:ns:b"):
            self.authority.grant(
                grant_id="append:" + namespace, principal_id="urn:peer:a",
                action="assertion.append", resource_type="namespace", resource_id=namespace,
                issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
                authority_evidence=["synthetic local owner fixture"], evidence=["unit test grant"],
            )
        for namespace in ("urn:ns:a", "urn:ns:b"):
            self.authority.grant(
                grant_id="read:" + namespace, principal_id="urn:kernel:local",
                action="assertion.read", resource_type="namespace", resource_id=namespace,
                issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
                authority_evidence=["synthetic local owner fixture"], evidence=["unit test grant"],
            )
        self.authority.grant(
            grant_id="revoke:urn:ns:a", principal_id="urn:authority:local",
            action="assertion.revoke", resource_type="namespace", resource_id="urn:ns:a",
            issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
            authority_evidence=["synthetic local owner fixture"], evidence=["unit test grant"],
        )
        self.srr = SrrCompatibilityAdapter(self.store, authority=self.authority, writer=self.store.add_assertion, principal_id="urn:kernel:local", max_query_limit=10)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def assertion(self, assertion_id="a1", namespace="urn:ns:a", obj=None):
        return SrrAssertion(
            assertion_id=assertion_id, namespace_id=namespace, graph_id="urn:graph:network",
            subject=iri("urn:node:a"), predicate=iri("urn:rel:provides"),
            object=obj or iri("urn:resource:radio"), asserted_by="urn:peer:a",
            asserted_at=1796860800, source_ref="urn:evidence:local",
        )

    def test_kernel_reverse_lookup_uses_oracle_store(self):
        self.srr.add(self.assertion())
        rows = self.srr.by_object(iri("urn:resource:radio"), namespace_id="urn:ns:a")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["subject"], {"Iri": "urn:node:a"})
        self.assertEqual(rows[0]["object"], {"Iri": "urn:resource:radio"})
        self.assertEqual(self.store.reverse_lookup(
            {"term_type": "iri", "value": "urn:resource:radio"},
            namespace_id="urn:ns:a",
        )[0]["assertion_id"], "a1")

    def test_namespace_isolation_is_mandatory(self):
        self.srr.add(self.assertion(namespace="urn:ns:a"))
        self.srr.add(self.assertion("a2", namespace="urn:ns:b"))
        self.assertEqual(len(self.srr.by_subject(iri("urn:node:a"), namespace_id="urn:ns:a")), 1)
        self.assertEqual(len(self.srr.by_subject(iri("urn:node:a"), namespace_id="urn:ns:b")), 1)
        with self.assertRaises(TypeError):
            self.srr.by_subject(iri("urn:node:a"))

    def test_typed_literal_and_iri_do_not_collide(self):
        self.srr.add(self.assertion(obj=lit("radio", "xsd:string")))
        self.assertEqual(self.srr.by_object(iri("radio"), namespace_id="urn:ns:a"), ())
        self.assertEqual(len(self.srr.by_object(lit("radio", "xsd:string"), namespace_id="urn:ns:a")), 1)

    def test_revoked_assertion_hidden_from_active_kernel_read(self):
        self.srr.add(self.assertion())
        self.srr.revoke("a1", "urn:authority:local", "stale relationship")
        self.assertEqual(self.srr.by_object(iri("urn:resource:radio"), namespace_id="urn:ns:a"), ())
        historical = self.srr.by_object(
            iri("urn:resource:radio"), namespace_id="urn:ns:a", include_inactive=True,
        )
        self.assertEqual(historical[0]["lifecycle"], "revoked")

    def test_srr_writes_fail_closed_without_authority_registry(self):
        unguarded = SrrCompatibilityAdapter(self.store, principal_id="urn:kernel:local")
        with self.assertRaises(SrrCompatibilityError):
            unguarded.add(self.assertion())
        with self.assertRaises(SrrCompatibilityError):
            unguarded.revoke("missing", "urn:authority:local", "not authorized")

    def test_srr_write_requires_node_bound_signer(self):
        unsigned = SrrCompatibilityAdapter(
            self.store, authority=self.authority, principal_id="urn:kernel:local",
        )
        with self.assertRaises(SrrCompatibilityError):
            unsigned.add(self.assertion())

    def test_namespace_read_requires_exact_reader_grant(self):
        untrusted = SrrCompatibilityAdapter(
            self.store, authority=self.authority, principal_id="urn:kernel:untrusted",
        )
        with self.assertRaises(SrrCompatibilityError):
            untrusted.by_object(iri("urn:resource:radio"), namespace_id="urn:ns:a")

    def test_revoked_authority_grant_blocks_future_writes(self):
        self.authority.revoke("append:urn:ns:a", issuer_id="owner:local", reason="test revocation")
        with self.assertRaises(SrrCompatibilityError):
            self.srr.add(self.assertion())

    def test_query_limit_is_bounded(self):
        with self.assertRaises(SrrCompatibilityError):
            self.srr.by_subject(iri("urn:node:a"), namespace_id="urn:ns:a", limit=11)

    def test_reopen_keeps_same_canonical_records(self):
        self.srr.add(self.assertion())
        self.store.close()
        self.store = OracleAssertionStore(self.path)
        self.authority = OracleAuthorityRegistry(self.store, owner_principal_id="owner:local")
        self.srr = SrrCompatibilityAdapter(self.store, authority=self.authority, writer=self.store.add_assertion, principal_id="urn:kernel:local")
        self.assertEqual(len(self.srr.by_object(iri("urn:resource:radio"), namespace_id="urn:ns:a")), 1)


if __name__ == "__main__":
    unittest.main()
