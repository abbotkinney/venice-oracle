import json
import unittest
from oracle_api import create_app
from test_oracle_store import envelope, term
from store import OracleAssertionStore
from authority import OracleAuthorityRegistry

class OracleApiTests(unittest.TestCase):
    def setUp(self):
        self.store=OracleAssertionStore()
        self.store.add_assertion(envelope())
    def tearDown(self): self.store.close()

    def request(self,path,*,method="GET",query="",principal=None,allowed=True):
        app=create_app(self.store,
            principal_resolver=lambda _env: principal,
            authorize=lambda _principal,_action,_namespace: allowed)
        env={"REQUEST_METHOD":method,"PATH_INFO":path,"QUERY_STRING":query}
        captured={}
        def start(status,headers): captured["status"]=status; captured["headers"]=headers
        body=b"".join(app(env,start))
        return captured["status"],json.loads(body),dict(captured["headers"])

    def test_health_is_public_and_read_only(self):
        status,body,headers=self.request("/health")
        self.assertEqual(status,"200 OK"); self.assertTrue(body["read_only"])
        self.assertEqual(headers["Cache-Control"],"no-store")

    def test_default_identity_is_deny(self):
        app=create_app(self.store)
        captured={}
        body=b"".join(app({"REQUEST_METHOD":"GET","PATH_INFO":"/v1/assertions/urn:venice:assertion:a","QUERY_STRING":""},
            lambda status,headers: captured.update(status=status)))
        self.assertEqual(captured["status"],"401 Unauthorized")
        self.assertEqual(json.loads(body)["error"],"authentication_required")

    def test_authorized_assertion_read(self):
        status,body,_=self.request("/v1/assertions/urn:venice:assertion:a",principal="test-principal")
        self.assertEqual(status,"200 OK")
        self.assertEqual(body["assertion"]["assertion_id"],"urn:venice:assertion:a")

    def test_denied_namespace_is_not_disclosed(self):
        status,body,_=self.request("/v1/assertions/urn:venice:assertion:a",principal="test-principal",allowed=False)
        self.assertEqual(status,"404 Not Found"); self.assertEqual(body["error"],"not_found")

    def test_reverse_lookup_requires_namespace_and_is_bounded(self):
        status,body,_=self.request("/v1/relationships/incoming",query="target=urn%3Avenice%3Anode%3Ab",principal="test-principal")
        self.assertEqual(status,"400 Bad Request")
        status,body,_=self.request("/v1/relationships/incoming",query="target=urn%3Avenice%3Anode%3Ab&namespace_id=urn%3Avenice%3Anamespace%3Atest&limit=1",principal="test-principal")
        self.assertEqual(status,"200 OK"); self.assertEqual(body["count"],1)

    def test_kernel_srr_reverse_lookup_is_namespace_scoped_and_compatible(self):
        status,body,_=self.request(
            "/v1/srr/object",
            query="kind=iri&value=urn%3Avenice%3Anode%3Ab&namespace_id=urn%3Avenice%3Anamespace%3Atest&limit=10",
            principal="kernel",
        )
        self.assertEqual(status,"200 OK")
        self.assertEqual(body["count"],1)
        self.assertEqual(body["assertions"][0]["subject"],{"Iri":"urn:venice:node:a"})
        self.assertEqual(body["assertions"][0]["object"],{"Iri":"urn:venice:node:b"})
        status,_,_=self.request(
            "/v1/srr/object",
            query="kind=iri&value=urn%3Avenice%3Anode%3Ab&namespace_id=urn%3Aother",
            principal="kernel",allowed=False,
        )
        self.assertEqual(status,"404 Not Found")

    def test_srr_subject_and_predicate_reject_literals(self):
        for path in ("/v1/srr/subject", "/v1/srr/predicate"):
            status,body,_=self.request(
                path,query="kind=literal&value=x&namespace_id=urn%3Avenice%3Anamespace%3Atest",
                principal="kernel",
            )
            self.assertEqual(status,"400 Bad Request")

    def test_invalid_or_excessive_limit_rejected(self):
        status,_,_=self.request("/v1/relationships/incoming",query="target=x&namespace_id=n&limit=501",principal="test-principal")
        self.assertEqual(status,"400 Bad Request")


    def test_persisted_authority_registry_controls_api_reads(self):
        authority = OracleAuthorityRegistry(self.store, owner_principal_id="owner:local")
        authority.grant(
            grant_id="api-read", principal_id="kernel", action="assertion.read",
            resource_type="namespace", resource_id="urn:venice:namespace:test",
            issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
            authority_evidence=["owner approval fixture"], evidence=["API read grant"],
        )
        app = create_app(
            self.store, principal_resolver=lambda _env: "kernel", authority=authority,
        )
        authority.grant(
            grant_id="api-relationship-read", principal_id="kernel", action="relationship.read",
            resource_type="namespace", resource_id="urn:venice:namespace:test",
            issuer_id="owner:local", expires_at="2099-01-01T00:00:00Z",
            authority_evidence=["owner approval fixture"], evidence=["API relationship read grant"],
        )
        status_app = create_app(
            self.store, principal_resolver=lambda _env: "kernel", authority=authority,
        )
        captured_relationship = {}
        relationship_body = b"".join(status_app(
            {"REQUEST_METHOD":"GET","PATH_INFO":"/v1/relationships/incoming",
             "QUERY_STRING":"target=urn%3Avenice%3Anode%3Ab&namespace_id=urn%3Avenice%3Anamespace%3Atest"},
            lambda status, headers: captured_relationship.update(status=status),
        ))
        self.assertEqual(captured_relationship["status"], "200 OK")
        self.assertEqual(json.loads(relationship_body)["count"], 1)

        captured = {}
        body = b"".join(app(
            {"REQUEST_METHOD":"GET","PATH_INFO":"/v1/assertions/urn:venice:assertion:a","QUERY_STRING":""},
            lambda status, headers: captured.update(status=status),
        ))
        self.assertEqual(captured["status"], "200 OK")
        self.assertEqual(json.loads(body)["assertion"]["assertion_id"], "urn:venice:assertion:a")

        authority.revoke("api-read", issuer_id="owner:local", reason="read scope withdrawn")
        captured.clear()
        body = b"".join(app(
            {"REQUEST_METHOD":"GET","PATH_INFO":"/v1/assertions/urn:venice:assertion:a","QUERY_STRING":""},
            lambda status, headers: captured.update(status=status),
        ))
        self.assertEqual(captured["status"], "404 Not Found")

    def test_write_methods_rejected(self):
        status,body,_=self.request("/v1/assertions/urn:venice:assertion:a",method="POST",principal="test-principal")
        self.assertEqual(status,"405 Method Not Allowed")

    def test_unknown_paths_not_found(self):
        status,_,_=self.request("/private",principal="test-principal")
        self.assertEqual(status,"404 Not Found")

if __name__=="__main__": unittest.main()
