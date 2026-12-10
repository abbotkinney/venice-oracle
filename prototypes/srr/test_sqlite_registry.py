import tempfile
import unittest
from pathlib import Path
from semantic_relationship_registry import Assertion, Provenance, RegistryError, Term
from sqlite_registry import SQLiteSrrRegistry, assertion_to_rust_json

def iri(v): return Term("iri", v)
def lit(v, datatype=None): return Term("literal", v, datatype=datatype)
def make(i,s,p,o):
    return Assertion(i,iri(s),iri(p),o,Provenance("node-a",10,"lweb://ns/evidence/1/1","srr/0.1","sha256:"+"a"*64))

class SQLiteSrrTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"srr.db"
        self.db=SQLiteSrrRegistry(self.path,max_assertions=8,max_query_limit=4,max_traversal=8)
        self.a=make("a1","node:1","provides",iri("radio:1"))
        self.b=make("a2","radio:1","supports",iri("service:voice"))
        self.c=make("a3","service:voice","state",lit("reported-online"))
        for a in (self.a,self.b,self.c): self.db.add(a)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_three_sql_indexes_return_forward_reverse_and_predicate_matches(self):
        self.assertEqual(self.db.by_subject(iri("node:1")),(self.a,))
        self.assertEqual(self.db.by_object(iri("radio:1")),(self.a,))
        self.assertEqual(self.db.by_predicate(iri("supports")),(self.b,))

    def test_typed_literal_and_provenance_survive_persistence(self):
        self.assertEqual(self.db.by_object(lit("reported-online")),(self.c,))
        payload=assertion_to_rust_json(self.c)
        self.assertEqual(payload["object"],{"Literal":{"value":"reported-online","datatype":None,"language":None}})
        self.assertEqual(payload["provenance"]["asserted_by"],"node-a")

    def test_revoke_appends_event_without_deleting_assertion(self):
        self.db.revoke("a2","operator",20,"stale evidence")
        self.assertEqual(self.db.by_subject(iri("radio:1")),())
        self.assertEqual(self.db.by_subject(iri("radio:1"),include_inactive=True),(self.b,))
        self.assertEqual(self.db.assertion_count(),3)
        self.assertEqual(self.db.event_count(),1)

    def test_reopen_preserves_assertions_and_lifecycle(self):
        self.db.close()
        self.db=SQLiteSrrRegistry(self.path)
        self.assertEqual(self.db.by_subject(iri("node:1")),(self.a,))
        self.db.revoke("a1","operator",30,"removed")
        self.assertEqual(self.db.by_subject(iri("node:1")),())

    def test_query_and_walk_budgets_are_enforced(self):
        with self.assertRaises(RegistryError): self.db.by_subject(iri("node:1"),limit=5)
        with self.assertRaises(RegistryError): self.db.walk(iri("node:1"),max_depth=3,max_nodes=9)

    def test_duplicate_assertion_is_rejected(self):
        with self.assertRaises(Exception): self.db.add(self.a)

    def test_canonical_assertions_and_events_are_sql_immutable(self):
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.db._db.execute("UPDATE assertions SET subject_value='changed' WHERE assertion_id='a1'")
        self.db.revoke("a1", "operator", 20, "stale")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db._db.execute("DELETE FROM lifecycle_events")
\n    def test_read_only_http_api_returns_kernel_compatible_json(self):
        import json
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.request import urlopen, Request
        from urllib.error import HTTPError
        from server import make_handler
        server=ThreadingHTTPServer(("127.0.0.1",0),make_handler(self.db))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=f"http://127.0.0.1:{server.server_port}/v1/srr/subject?kind=iri&value=node%3A1&limit=10"
            with urlopen(url,timeout=3) as response:
                payload=json.loads(response.read())
            self.assertEqual(payload["assertions"][0]["subject"],{"Iri":"node:1"})
            self.assertEqual(payload["assertions"][0]["object"],{"Iri":"radio:1"})
            request=Request(f"http://127.0.0.1:{server.server_port}/v1/srr/subject",method="POST")
            with self.assertRaises(HTTPError) as error:urlopen(request,timeout=3)
            self.assertEqual(error.exception.code,405)
        finally:
            server.shutdown();server.server_close();thread.join(timeout=3)
\n    def test_api_bind_host_must_be_loopback(self):
        from server import validate_bind_host
        for host in ("127.0.0.1", "localhost", "::1"):
            validate_bind_host(host)
        for host in ("0.0.0.0", "192.0.2.10", "::"):
            with self.assertRaises(ValueError):
                validate_bind_host(host)
\n    def test_indexes_exist_for_subject_object_predicate(self):
        names={row[0] for row in self.db._db.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertTrue({"idx_srr_subject","idx_srr_object","idx_srr_predicate"}.issubset(names))

if __name__=="__main__": unittest.main()
