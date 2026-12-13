import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from prototypes.oracle_store.store import OracleAssertionStore
from prototypes.oracle_store.authority import OracleAuthorityRegistry
from prototypes.federation.runtime import (
    FederationError, FederationNode, PROTOCOL_VERSION, public_key_b64,
)


NAMESPACE = "urn:venice:namespace:shared"


def envelope(assertion_id, object_value="urn:venice:resource:radio"):
    return {
        "envelope_version": "oracle.assertion/0.1",
        "assertion_id": assertion_id,
        "graph": {"namespace_id": NAMESPACE, "graph_id": "urn:venice:graph:network"},
        "triple": {
            "subject": {"term_type": "iri", "value": "urn:venice:peer:alpha"},
            "predicate": {"term_type": "iri", "value": "urn:venice:rel:provides"},
            "object": {"term_type": "iri", "value": object_value},
        },
        "scope": {"environment": "test", "resource_scope": [], "conditions": [], "audience": []},
        "reporter": {"principal_id": "urn:venice:peer:alpha", "principal_type": "peer", "source_ref": "test"},
        "authority": {"authority_ref": "urn:venice:authority:unverified", "delegation_ref": None},
        "evidence": [],
        "validity": {"asserted_at": "2026-12-10T00:00:00Z", "valid_from": "2026-12-10T00:00:00Z", "valid_until": None},
        "semantics": {"schema_version": "oracle-assertion/0.1", "ontology_refs": []},
        "lifecycle": {"assertion_status": "recorded", "supersedes": [], "revokes": []},
        "verification": {"state": "unverified", "method": None, "verified_by": None, "verified_at": None, "verification_evidence_refs": []},
        "integrity": {"content_digest": None, "signature": None},
    }


class FederationRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.a_store = OracleAssertionStore()
        self.b_store = OracleAssertionStore()
        self.a_key = Ed25519PrivateKey.generate()
        self.b_key = Ed25519PrivateKey.generate()
        self.a_authority = self.authority_for(self.a_store, "oracle-a", "oracle-b")
        self.b_authority = self.authority_for(self.b_store, "oracle-b", "oracle-a")
        self.a = self.node("oracle-a", "key-a", self.a_key, self.a_store, "oracle-b", "key-b", self.b_key)
        self.b = self.node("oracle-b", "key-b", self.b_key, self.b_store, "oracle-a", "key-a", self.a_key)

    def tearDown(self):
        self.a_store.close()
        self.b_store.close()

    def authority_for(self, store, local_peer_id, remote_peer_id):
        authority = OracleAuthorityRegistry(store, owner_principal_id="owner:local")
        grants = [
            (local_peer_id, "federation.export", "namespace", NAMESPACE),
            (local_peer_id, "assertion.append", "namespace", NAMESPACE),
            (local_peer_id, "assertion.read", "namespace", NAMESPACE),
            (remote_peer_id, "federation.import", "namespace", NAMESPACE),
            (remote_peer_id, "federation.lifecycle.revoke", "namespace", NAMESPACE),
            ("urn:venice:authority:a", "assertion.revoke", "namespace", NAMESPACE),
            ("owner:local", "peer.revoke", "peer", remote_peer_id),
        ]
        for index, (principal, action, resource_type, resource_id) in enumerate(grants):
            grant_id = f"{local_peer_id}:fixture:{index}"
            if authority.db.execute("SELECT 1 FROM authority_grants WHERE grant_id=?", (grant_id,)).fetchone():
                continue
            authority.grant(
                grant_id=grant_id, principal_id=principal,
                action=action, resource_type=resource_type, resource_id=resource_id,
                issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
                authority_evidence=["synthetic owner approval"], evidence=["test fixture"],
            )
        return authority

    def node(self, peer_id, key_id, key, store, remote_id, remote_key_id, remote_key,
             namespaces=(NAMESPACE,), revoke_namespaces=(NAMESPACE,), clock=lambda: 1796860800):
        return FederationNode(
            store, peer_id=peer_id, key_id=key_id, private_key=key,
            owned_namespaces=[NAMESPACE],
            trusted_peers={remote_id: {
                "key_id": remote_key_id,
                "public_key": public_key_b64(remote_key.public_key()),
                "namespaces": list(namespaces),
                "revoke_namespaces": list(revoke_namespaces),
            }},
            authority=self.a_authority if peer_id == "oracle-a" else self.b_authority,
            clock=clock,
        )

    def test_missing_authority_registry_fails_closed(self):
        store = OracleAssertionStore()
        try:
            with self.assertRaises(FederationError):
                FederationNode(
                    store, peer_id="node-x", key_id="key-x",
                    private_key=Ed25519PrivateKey.generate(), owned_namespaces=[NAMESPACE],
                    trusted_peers={},
                )
        finally:
            store.close()

    def test_revoked_persisted_import_grant_denies_exchange(self):
        self.a.append_assertion(envelope("authority-denied"))
        self.b_authority.revoke("oracle-b:fixture:3", issuer_id="owner:local", reason="import scope withdrawn")
        with self.assertRaises(FederationError):
            self.a.synchronize(self.b)

    def test_two_independent_nodes_exchange_records_both_directions(self):
        self.a.append_assertion(envelope("assertion-a"))
        other = envelope("assertion-b")
        other["triple"]["subject"]["value"] = "urn:venice:peer:beta"
        self.b.append_assertion(other)
        result = self.a.synchronize(self.b)
        self.assertEqual(result["sent_to_remote"]["inserted"], 1)
        self.assertEqual(result["received_from_remote"]["inserted"], 1)
        self.assertEqual(self.a_store.get_assertion("assertion-b")["triple"]["subject"]["value"], "urn:venice:peer:beta")
        self.assertEqual(self.b_store.get_assertion("assertion-a")["triple"]["subject"]["value"], "urn:venice:peer:alpha")
        replicated = self.b_store.get_assertion("assertion-a")
        self.assertEqual(replicated["integrity"]["origin_peer"], "oracle-a")
        self.assertTrue(replicated["integrity"]["signature"])
        self.assertEqual(self.a_authority.recent_events(1)[0]["event_type"], "federation.bundle.imported")

    def test_node_srr_adapter_enforces_grants_and_signs_origin_identity(self):
        adapter = self.a.srr_adapter()
        assertion = SrrAssertion(
            assertion_id="srr-origin-signed", namespace_id=NAMESPACE, graph_id="urn:graph:test",
            subject=SrrTerm("iri", "urn:node:a"), predicate=SrrTerm("iri", "urn:rel:peer"),
            object=SrrTerm("iri", "urn:node:b"), asserted_by="oracle-a",
            asserted_at=1796860800, source_ref="test://kernel-srr",
        )
        saved = adapter.add(assertion)
        self.assertEqual(saved["integrity"]["origin_peer"], "oracle-a")
        self.assertTrue(saved["integrity"]["signature"])
        self.assertNotEqual(saved["authority"]["authority_ref"], "urn:venice:authority:unverified")
        found = adapter.by_object(SrrTerm("iri", "urn:node:b"), namespace_id=NAMESPACE)
        self.assertTrue(any(item["assertion_id"] == "srr-origin-signed" for item in found))

    def test_unsigned_local_assertion_cannot_be_exported(self):
        self.a_store.add_assertion(envelope("legacy-unsigned"))
        challenge = self.a.create_challenge("oracle-b")
        ack = self.b.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        with self.assertRaises(FederationError):
            self.a._make_bundle("oracle-b", challenge["nonce"])

    def test_origin_signature_tampering_is_rejected_even_with_resigned_transport_bundle(self):
        from prototypes.federation.runtime import _sign
        self.a.append_assertion(envelope("origin-tamper"))
        challenge = self.a.create_challenge("oracle-b")
        ack = self.b.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        bundle = self.a._make_bundle("oracle-b", challenge["nonce"])
        changed = bundle["records"][0]["envelope"]
        changed["reporter"]["principal_id"] = "urn:forged:reporter"
        changed["integrity"]["content_digest"] = None
        bundle["records"][0]["envelope"] = OracleAssertionStore.validate(changed)
        bundle = _sign(self.a_key, {key: value for key, value in bundle.items() if key != "signature"})
        with self.assertRaises(FederationError):
            self.b.receive_bundle(bundle)

    def test_replay_of_consumed_bundle_is_rejected(self):
        self.a.append_assertion(envelope("assertion-a"))
        challenge = self.a.create_challenge("oracle-b")
        ack = self.b.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        bundle = self.a._make_bundle("oracle-b", challenge["nonce"])
        self.b.receive_bundle(bundle)
        with self.assertRaises(FederationError):
            self.b.receive_bundle(bundle)

    def test_consumed_bundle_replay_survives_store_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "oracle-b.sqlite3"
            persistent_store = OracleAssertionStore(path)
            persistent_authority = self.authority_for(persistent_store, "oracle-b", "oracle-a")
            receiver = FederationNode(
                persistent_store, peer_id="oracle-b", key_id="key-b",
                private_key=self.b_key, owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a",
                    "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE],
                    "revoke_namespaces": [NAMESPACE],
                }},
                authority=persistent_authority, clock=lambda: 1796860800,
            )
            self.a.append_assertion(envelope("durable-replay"))
            challenge = self.a.create_challenge("oracle-b")
            acknowledgement = receiver.accept_challenge(challenge)
            self.a.verify_challenge_ack("oracle-b", challenge, acknowledgement)
            bundle = self.a._make_bundle("oracle-b", challenge["nonce"])
            receiver.receive_bundle(bundle)
            persistent_store.close()

            reopened_store = OracleAssertionStore(path)
            reopened_authority = self.authority_for(reopened_store, "oracle-b", "oracle-a")
            reopened = FederationNode(
                reopened_store, peer_id="oracle-b", key_id="key-b",
                private_key=self.b_key, owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a",
                    "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE],
                    "revoke_namespaces": [NAMESPACE],
                }},
                authority=reopened_authority, clock=lambda: 1796860800,
            )
            try:
                with self.assertRaises(FederationError):
                    reopened.receive_bundle(bundle)
            finally:
                reopened_store.close()

    def test_stale_or_unpinned_identity_is_rejected(self):
        wrong = Ed25519PrivateKey.generate()
        with self.assertRaises(FederationError):
            self.node(
                "oracle-b", "key-b", self.b_key, self.b_store,
                "oracle-a", "key-a", wrong,
            )

    def test_stale_descriptor_is_rejected(self):
        stale = self.a.descriptor()
        stale["created_at"] -= 301
        from prototypes.federation.runtime import _sign
        stale = _sign(self.a_key, {k:v for k,v in stale.items() if k != "signature"})
        with self.assertRaises(FederationError):
            self.b._trusted_descriptor(stale)

    def test_revoked_peer_is_rejected(self):
        revoked = self.node(
            "oracle-b", "key-b", self.b_key, self.b_store,
            "oracle-a", "key-a", self.a_key,
        )
        revoked.trusted_peers["oracle-a"]["revoked"] = True
        with self.assertRaises(FederationError):
            revoked.accept_challenge(self.a.create_challenge("oracle-b"))

    def test_peer_pin_and_scope_agreement_are_persisted(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "oracle.sqlite3"
            store = OracleAssertionStore(path)
            authority = self.authority_for(store, "oracle-b", "oracle-a")
            node = FederationNode(
                store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
                owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE], "revoke_namespaces": [],
                }},
                authority=authority,
            )
            row = store.db.execute(
                "SELECT key_id,namespaces_json,revoke_namespaces_json,revoked FROM federation_peer_pins WHERE peer_id='oracle-a'"
            ).fetchone()
            self.assertEqual(row["key_id"], "key-a")
            self.assertEqual(row["revoked"], 0)
            local_identity = store.db.execute("SELECT peer_id,key_id FROM federation_local_identity WHERE singleton=1").fetchone()
            self.assertEqual((local_identity["peer_id"], local_identity["key_id"]), ("oracle-b", "key-b"))
            agreement = store.db.execute("SELECT status,namespaces_json FROM federation_agreements WHERE local_peer_id='oracle-b' AND remote_peer_id='oracle-a'").fetchone()
            self.assertEqual(agreement["status"], "active")
            self.assertEqual(agreement["namespaces_json"], '["' + NAMESPACE + '"]')
            memberships = store.db.execute("SELECT peer_id,status FROM federation_memberships ORDER BY peer_id").fetchall()
            self.assertEqual([(row["peer_id"], row["status"]) for row in memberships], [("oracle-a", "active"), ("oracle-b", "active")])
            store.close()
            reopened_store = OracleAssertionStore(path)
            reopened_authority = self.authority_for(reopened_store, "oracle-b", "oracle-a")
            reopened = FederationNode(
                reopened_store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
                owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE], "revoke_namespaces": [],
                }},
                authority=reopened_authority,
            )
            try:
                self.assertEqual(reopened.peer_pin_history("oracle-a")[0]["event_type"], "pinned")
            finally:
                reopened_store.close()

    def test_persisted_identity_and_agreement_scopes_are_immutable(self):
        with self.assertRaises(Exception):
            self.b_store.db.execute(
                "UPDATE federation_peer_pins SET public_key='attacker-key' WHERE peer_id='oracle-a'"
            )
            self.b_store.db.commit()
        with self.assertRaises(Exception):
            self.b_store.db.execute(
                "UPDATE federation_agreements SET namespaces_json='[]' WHERE local_peer_id='oracle-b' AND remote_peer_id='oracle-a'"
            )
            self.b_store.db.commit()
        with self.assertRaises(Exception):
            self.b_store.db.execute(
                "UPDATE federation_local_identity SET key_id='rotated' WHERE singleton=1"
            )
            self.b_store.db.commit()

    def test_local_identity_key_rotation_requires_explicit_workflow(self):
        with self.assertRaises(FederationError):
            FederationNode(
                self.b_store, peer_id="oracle-b", key_id="key-b-rotated",
                private_key=Ed25519PrivateKey.generate(), owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE], "revoke_namespaces": [NAMESPACE],
                }},
                authority=self.b_authority,
            )

    def test_peer_revocation_is_durable_and_sticky(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "oracle.sqlite3"
            store = OracleAssertionStore(path)
            authority = self.authority_for(store, "oracle-b", "oracle-a")
            config = {"oracle-a": {
                "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                "namespaces": [NAMESPACE], "revoke_namespaces": [],
            }}
            node = FederationNode(
                store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
                owned_namespaces=[NAMESPACE], trusted_peers=config, authority=authority,
            )
            node.revoke_peer("oracle-a", actor_ref="owner:local", reason="owner withdrew federation trust")
            store.close()
            reopened_store = OracleAssertionStore(path)
            reopened_authority = self.authority_for(reopened_store, "oracle-b", "oracle-a")
            reopened = FederationNode(
                reopened_store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
                owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE], "revoke_namespaces": [],
                }}, authority=reopened_authority,
            )
            try:
                self.assertTrue(reopened.trusted_peers["oracle-a"]["revoked"])
                self.assertEqual(reopened.peer_pin_history("oracle-a")[-1]["event_type"], "revoked")
                membership = reopened_store.db.execute("SELECT status FROM federation_memberships WHERE peer_id='oracle-a'").fetchone()
                agreement = reopened_store.db.execute("SELECT status FROM federation_agreements WHERE remote_peer_id='oracle-a'").fetchone()
                self.assertEqual(membership["status"], "revoked")
                self.assertEqual(agreement["status"], "revoked")
                with self.assertRaises(Exception):
                    reopened_store.db.execute(
                        "UPDATE federation_memberships SET status='active' WHERE peer_id='oracle-a'"
                    )
                    reopened_store.db.commit()
                with self.assertRaises(FederationError):
                    reopened.accept_challenge(self.a.create_challenge("oracle-b"))
            finally:
                reopened_store.close()

    def test_existing_peer_pin_cannot_be_silently_replaced(self):
        with self.assertRaises(FederationError):
            FederationNode(
                self.b_store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
                owned_namespaces=[NAMESPACE],
                trusted_peers={"oracle-a": {
                    "key_id": "key-a-rotated", "public_key": public_key_b64(self.a_key.public_key()),
                    "namespaces": [NAMESPACE], "revoke_namespaces": [NAMESPACE],
                }},
                authority=self.b_authority,
            )

    def test_invalid_peer_configuration_types_are_rejected(self):
        store = OracleAssertionStore()
        authority = OracleAuthorityRegistry(store, owner_principal_id="owner:local")
        try:
            with self.assertRaises(FederationError):
                FederationNode(
                    store, peer_id="node-x", key_id="key-x",
                    private_key=Ed25519PrivateKey.generate(), owned_namespaces=[NAMESPACE],
                    trusted_peers={"node-y":{"key_id":True,"public_key":public_key_b64(self.b_key.public_key())}},
                    authority=authority,
                )
        finally:
            store.close()


    def test_namespace_scope_is_enforced(self):
        restricted = self.node(
            "oracle-b", "key-b", self.b_key, self.b_store,
            "oracle-a", "key-a", self.a_key,
            namespaces=("urn:venice:namespace:other",),
            revoke_namespaces=(),
        )
        self.a.append_assertion(envelope("assertion-a"))
        challenge = self.a.create_challenge("oracle-b")
        ack = restricted.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        bundle = self.a._make_bundle("oracle-b", challenge["nonce"])
        with self.assertRaises(FederationError):
            restricted.receive_bundle(bundle)

    def test_low_level_lifecycle_write_without_authority_receipt_cannot_be_exported(self):
        self.a.append_assertion(envelope("unauthorized-local-revoke"))
        self.a_store.append_lifecycle_event(
            "unauthorized-local-revoke", "revoked",
            actor_ref="urn:unapproved:actor", reason="direct low-level store bypass",
        )
        challenge = self.a.create_challenge("oracle-b")
        ack = self.b.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        with self.assertRaises(FederationError):
            self.a._make_bundle("oracle-b", challenge["nonce"])

    def test_revocation_propagates_only_under_explicit_lifecycle_scope(self):
        self.a.append_assertion(envelope("assertion-a"))
        self.a.synchronize(self.b)
        self.a.srr_adapter().revoke(
            "assertion-a", "urn:venice:authority:a", "relationship withdrawn",
        )
        result = self.a.synchronize(self.b)
        self.assertEqual(result["sent_to_remote"]["lifecycle_applied"], 1)
        self.assertEqual(self.b_store.current_status("assertion-a"), "revoked")

    def test_remote_revocation_without_explicit_grant_is_ignored(self):
        self.a.append_assertion(envelope("revocation-scope"))
        self.a.srr_adapter().revoke(
            "revocation-scope", "urn:venice:authority:a", "withdrawn",
        )
        restricted_store = OracleAssertionStore()
        restricted_authority = self.authority_for(restricted_store, "oracle-b", "oracle-a")
        restricted = FederationNode(
            restricted_store, peer_id="oracle-b", key_id="key-b", private_key=self.b_key,
            owned_namespaces=[NAMESPACE],
            trusted_peers={"oracle-a": {
                "key_id": "key-a", "public_key": public_key_b64(self.a_key.public_key()),
                "namespaces": [NAMESPACE], "revoke_namespaces": [],
            }},
            authority=restricted_authority, clock=lambda: 1796860800,
        )
        try:
            challenge = self.a.create_challenge("oracle-b")
            ack = restricted.accept_challenge(challenge)
            self.a.verify_challenge_ack("oracle-b", challenge, ack)
            result = restricted.receive_bundle(self.a._make_bundle("oracle-b", challenge["nonce"]))
            self.assertEqual(result["lifecycle_ignored"], 1)
            self.assertEqual(restricted_store.current_status("revocation-scope"), "recorded")
        finally:
            restricted_store.close()

    def test_challenge_ttl_is_sixty_seconds(self):
        challenge = self.a.create_challenge("oracle-b")
        self.b.clock = lambda: challenge["issued_at"] + 61
        with self.assertRaises(FederationError):
            self.b.accept_challenge(challenge)

    def test_pending_challenge_limits_are_enforced(self):
        outbound = [self.a.create_challenge("oracle-b") for _ in range(4)]
        with self.assertRaises(FederationError):
            self.a.create_challenge("oracle-b")
        for challenge in outbound:
            ack = self.b.accept_challenge(challenge)
            self.a.verify_challenge_ack("oracle-b", challenge, ack)
        for _ in range(4):
            challenge = self.a.create_challenge("oracle-b")
            ack = self.b.accept_challenge(challenge)
            self.a.verify_challenge_ack("oracle-b", challenge, ack)
        challenge = self.a.create_challenge("oracle-b")
        with self.assertRaises(FederationError):
            self.b.accept_challenge(challenge)

    def test_replayed_challenge_is_rejected(self):
        challenge = self.a.create_challenge("oracle-b")
        self.b.accept_challenge(challenge)
        with self.assertRaises(FederationError):
            self.b.accept_challenge(challenge)

    def test_content_conflict_is_preserved_and_reported(self):
        self.a.append_assertion(envelope("same-id", "urn:venice:resource:alpha"))
        self.b.append_assertion(envelope("same-id", "urn:venice:resource:beta"))
        result = self.a.synchronize(self.b)
        self.assertEqual(result["sent_to_remote"]["conflicts"], ["same-id"])
        self.assertEqual(
            self.b_store.get_assertion("same-id")["triple"]["object"]["value"],
            "urn:venice:resource:beta",
        )
        self.assertEqual(
            self.b_store.db.execute("SELECT COUNT(*) FROM federation_conflicts").fetchone()[0], 1,
        )

    def test_partition_recovery_is_idempotent(self):
        self.a.append_assertion(envelope("offline-record"))
        self.assertEqual(self.b_store.find(namespace_id=NAMESPACE), [])
        first = self.a.synchronize(self.b)
        second = self.a.synchronize(self.b)
        self.assertEqual(first["sent_to_remote"]["inserted"], 1)
        self.assertEqual(second["sent_to_remote"]["duplicates"], 1)
        self.assertEqual(len(self.b_store.find(namespace_id=NAMESPACE)), 1)

    def test_tampered_bundle_signature_is_rejected(self):
        self.a.append_assertion(envelope("assertion-a"))
        challenge = self.a.create_challenge("oracle-b")
        ack = self.b.accept_challenge(challenge)
        self.a.verify_challenge_ack("oracle-b", challenge, ack)
        bundle = self.a._make_bundle("oracle-b", challenge["nonce"])
        bundle["records"][0]["envelope"]["assertion_id"] = "forged"
        with self.assertRaises(FederationError):
            self.b.receive_bundle(bundle)

    def test_peer_sync_freshness_expires_after_partition(self):
        self.a.append_assertion(envelope("freshness"))
        self.a.synchronize(self.b)
        self.assertTrue(self.a.peer_status("oracle-b")["fresh"])
        self.a.clock = lambda: 1796860800 + 301
        self.assertFalse(self.a.peer_status("oracle-b")["fresh"])

    def test_incompatible_protocol_version_is_rejected(self):
        challenge = self.a.create_challenge("oracle-b")
        challenge["protocol_version"] = "oracle-federation/99"
        with self.assertRaises(FederationError):
            self.b.accept_challenge(challenge)

    def test_two_independent_nodes_sync_over_http_transport(self):
        import threading
        from wsgiref.simple_server import make_server
        from prototypes.federation.runtime import FederationHTTPApp, FederationHTTPClient

        server_a = make_server("127.0.0.1", 0, FederationHTTPApp(self.a))
        server_b = make_server("127.0.0.1", 0, FederationHTTPApp(self.b))
        thread_a = threading.Thread(target=server_a.serve_forever, daemon=True)
        thread_b = threading.Thread(target=server_b.serve_forever, daemon=True)
        thread_a.start(); thread_b.start()
        try:
            self.a.append_assertion(envelope("http-a"))
            client_a = FederationHTTPClient(self.a, f"http://127.0.0.1:{server_b.server_port}")
            result_a = client_a.sync_once("oracle-b")
            self.assertEqual(result_a["remote_result"]["inserted"], 1)
            self.assertEqual(self.b_store.get_assertion("http-a")["assertion_id"], "http-a")

            record_b = envelope("http-b")
            record_b["triple"]["subject"]["value"] = "urn:venice:peer:beta"
            self.b.append_assertion(record_b)
            client_b = FederationHTTPClient(self.b, f"http://127.0.0.1:{server_a.server_port}")
            result_b = client_b.sync_once("oracle-a")
            self.assertEqual(result_b["remote_result"]["inserted"], 1)
            self.assertEqual(self.a_store.get_assertion("http-b")["assertion_id"], "http-b")
        finally:
            server_a.shutdown(); server_b.shutdown()
            server_a.server_close(); server_b.server_close()
            thread_a.join(timeout=3); thread_b.join(timeout=3)

    def test_non_loopback_http_transport_is_rejected(self):
        from prototypes.federation.runtime import FederationHTTPClient
        with self.assertRaises(FederationError):
            FederationHTTPClient(self.a, "http://federation.example.net")
        with self.assertRaises(FederationError):
            FederationHTTPClient(self.a, "https://user:secret@federation.example.net")
        with self.assertRaises(FederationError):
            FederationHTTPClient(self.a, "https://federation.example.net?token=secret")

    def test_unknown_signed_message_fields_are_rejected_by_schema(self):
        challenge = self.a.create_challenge("oracle-b")
        challenge["unrecognized"] = "must not be silently accepted"
        with self.assertRaises(FederationError):
            self.b.accept_challenge(challenge)

    def test_protocol_version_is_explicit(self):
        self.assertEqual(PROTOCOL_VERSION, "oracle-federation/0.1")
        descriptor = self.a.descriptor()
        self.assertIn(PROTOCOL_VERSION, descriptor["protocol_versions"])


if __name__ == "__main__":
    unittest.main()
