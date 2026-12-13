import tempfile
import unittest
from pathlib import Path
from store import AssertionError, OracleAssertionStore

def term(value,kind="iri"): return {"term_type":kind,"value":value}
def envelope(aid="urn:venice:assertion:a",subject="urn:venice:node:a",predicate="urn:venice:rel:connectsTo",obj="urn:venice:node:b"):
    return {
      "envelope_version":"oracle.assertion/0.1","assertion_id":aid,
      "graph":{"namespace_id":"urn:venice:namespace:test","graph_id":"urn:venice:graph:network"},
      "triple":{"subject":term(subject),"predicate":term(predicate),"object":term(obj)},
      "scope":{"environment":"test","resource_scope":[],"conditions":[],"audience":[]},
      "reporter":{"principal_id":"urn:venice:agent:test","principal_type":"agent"},
      "authority":{"authority_ref":"urn:venice:authority:test","delegation_ref":None},
      "evidence":[],"validity":{"asserted_at":"2026-12-09T00:00:00Z","valid_from":"2026-12-09T00:00:00Z","valid_until":None},
      "semantics":{"schema_version":"venice-assertion-vocabulary/0.1","ontology_refs":[]},
      "lifecycle":{"assertion_status":"recorded","supersedes":[],"revokes":[]},
      "verification":{"state":"unverified","method":None,"verified_by":None,"verified_at":None,"verification_evidence_refs":[]},
      "integrity":{"content_digest":None,"signature":None}
    }

class OracleAssertionStoreTests(unittest.TestCase):
    def setUp(self): self.store=OracleAssertionStore()
    def tearDown(self): self.store.close()
    def test_digest_and_fetch(self):
        saved=self.store.add_assertion(envelope())
        self.assertTrue(saved["integrity"]["content_digest"].startswith("sha256:"))
        self.assertEqual(saved["current_status"],"recorded")
    def test_idempotent_replay(self):
        self.store.add_assertion(envelope()); self.store.add_assertion(envelope())
        self.assertEqual(len(self.store.lifecycle_history("urn:venice:assertion:a")),1)
    def test_id_collision_rejected(self):
        self.store.add_assertion(envelope())
        with self.assertRaises(AssertionError): self.store.add_assertion(envelope(obj="urn:venice:node:c"))
    def test_iri_and_literal_are_distinct(self):
        self.store.add_assertion(envelope())
        literal=envelope(aid="urn:venice:assertion:literal",obj="available")
        literal["triple"]["object"]={"term_type":"literal","value":"available","datatype":"xsd:string"}
        self.store.add_assertion(literal)
        self.assertEqual(len(self.store.reverse_lookup(term("available"))),0)
        self.assertEqual(len(self.store.reverse_lookup({"term_type":"literal","value":"available","datatype":"xsd:string"})),1)
    def test_reverse_lookup(self):
        self.store.add_assertion(envelope())
        rows=self.store.reverse_lookup(term("urn:venice:node:b"))
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]["triple"]["subject"]["value"],"urn:venice:node:a")
    def test_forward_lookup(self):
        self.store.add_assertion(envelope())
        self.store.add_assertion(envelope("urn:venice:assertion:b",obj="urn:venice:node:c"))
        self.assertEqual(len(self.store.forward_lookup(term("urn:venice:node:a"),predicate=term("urn:venice:rel:connectsTo"))),2)
    def test_status_filter_is_applied_before_limit(self):
        for aid in ("urn:venice:assertion:a","urn:venice:assertion:b","urn:venice:assertion:c"):
            self.store.add_assertion(envelope(aid=aid))
        self.store.append_lifecycle_event("urn:venice:assertion:a","revoked",reason="stale")
        self.store.append_lifecycle_event("urn:venice:assertion:b","expired",reason="stale")
        active=self.store.find(object=term("urn:venice:node:b"),include_statuses=("recorded",),limit=1)
        self.assertEqual([row["assertion_id"] for row in active],["urn:venice:assertion:c"])
        self.assertEqual(self.store.find(object=term("urn:venice:node:b"),include_statuses=(),limit=1),[])
        with self.assertRaises(AssertionError):
            self.store.find(object=term("urn:venice:node:b"),include_statuses=("active",),limit=1)
    def test_append_only_lifecycle(self):
        self.store.add_assertion(envelope())
        self.store.append_lifecycle_event("urn:venice:assertion:a","disputed",reason="conflicting observation")
        self.store.append_lifecycle_event("urn:venice:assertion:a","superseded",reason="new evidence")
        self.assertEqual(self.store.current_status("urn:venice:assertion:a"),"superseded")
        self.assertEqual(len(self.store.lifecycle_history("urn:venice:assertion:a")),3)
        self.assertEqual(self.store.get_assertion("urn:venice:assertion:a")["lifecycle"]["assertion_status"],"recorded")
    def test_reject_untyped_term(self):
        bad=envelope(); bad["triple"]["object"]={"value":"urn:venice:node:b"}
        with self.assertRaises(AssertionError): self.store.add_assertion(bad)
    def test_reject_oversized_terms_and_invalid_literal_metadata(self):
        oversized=envelope()
        oversized["triple"]["object"]["value"]="x"*2049
        with self.assertRaises(AssertionError): self.store.add_assertion(oversized)
        both=envelope()
        both["triple"]["object"]={"term_type":"literal","value":"x","datatype":"xsd:string","language":"en"}
        with self.assertRaises(AssertionError): self.store.add_assertion(both)
        iri_metadata=envelope()
        iri_metadata["triple"]["object"]={"term_type":"iri","value":"urn:x","datatype":"xsd:string"}
        with self.assertRaises(AssertionError): self.store.add_assertion(iri_metadata)

    def test_reject_missing_field(self):
        bad=envelope(); del bad["authority"]
        with self.assertRaises(AssertionError): self.store.add_assertion(bad)
    def test_bounded_walk(self):
        self.store.add_assertion(envelope())
        self.store.add_assertion(envelope("urn:venice:assertion:b","urn:venice:node:b","urn:venice:rel:connectsTo","urn:venice:node:c"))
        result=self.store.walk(term("urn:venice:node:a"),direction="out",max_depth=3)
        self.assertEqual(len(result["edges"]),2)
        limited=self.store.walk(term("urn:venice:node:a"),direction="out",max_depth=5,max_results=1)
        self.assertTrue(limited["truncated"])
    def test_sqlite_enforces_append_only_assertions_and_events(self):
        import sqlite3
        self.store.add_assertion(envelope())
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("UPDATE assertion_records SET graph_id='changed' WHERE assertion_id='urn:venice:assertion:a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("DELETE FROM assertion_records WHERE assertion_id='urn:venice:assertion:a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("UPDATE lifecycle_events SET status='revoked' WHERE assertion_id='urn:venice:assertion:a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("DELETE FROM lifecycle_events WHERE assertion_id='urn:venice:assertion:a'")

    def test_terminal_lifecycle_state_cannot_be_reopened(self):
        self.store.add_assertion(envelope())
        self.store.append_lifecycle_event("urn:venice:assertion:a","revoked",reason="owner revoked")
        with self.assertRaises(AssertionError):
            self.store.append_lifecycle_event("urn:venice:assertion:a","recorded",reason="attempted reactivation")

    def test_schema_is_versioned_and_reopen_is_idempotent(self):
        self.assertEqual(self.store.db.execute("PRAGMA user_version").fetchone()[0], 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "oracle.sqlite3"
            first = OracleAssertionStore(path)
            first.add_assertion(envelope())
            first.close()
            second = OracleAssertionStore(path)
            self.assertEqual(second.db.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(second.get_assertion("urn:venice:assertion:a")["current_status"], "recorded")
            second.close()

    def test_newer_database_schema_fails_closed(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "future.sqlite3"
            connection = sqlite3.connect(path)
            connection.execute("PRAGMA user_version = 99")
            connection.close()
            with self.assertRaisesRegex(RuntimeError, "newer than supported"):
                OracleAssertionStore(path)

    def test_file_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"oracle.sqlite3"; db=OracleAssertionStore(path); db.add_assertion(envelope()); db.close()
            reopened=OracleAssertionStore(path)
            self.assertEqual(reopened.get_assertion("urn:venice:assertion:a")["current_status"],"recorded")
            reopened.close()

if __name__=="__main__": unittest.main()
