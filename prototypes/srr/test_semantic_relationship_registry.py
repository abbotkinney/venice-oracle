import unittest
from semantic_relationship_registry import (
    Assertion, Provenance, RegistryError, SemanticRelationshipRegistry, Term
)

def iri(v): return Term("iri", v)
def literal(v, datatype=None): return Term("literal", v, datatype=datatype)
def assertion(i, s, p, o):
    return Assertion(i, iri(s), iri(p), o,
                     Provenance("node-a", 10, "lweb://ns/evidence/1/1",
                                "srr/0.1", "sha256:" + "a"*64))

class SrrTests(unittest.TestCase):
    def setUp(self):
        self.r = SemanticRelationshipRegistry(max_assertions=10, max_traversal=8)
        self.a = assertion("a1", "node:1", "provides", iri("radio:1"))
        self.b = assertion("a2", "radio:1", "supports", iri("service:voice"))
        self.c = assertion("a3", "service:voice", "status", literal("reported-online"))
        for a in (self.a, self.b, self.c): self.r.add(a)

    def test_subject_forward_index(self):
        self.assertEqual(self.r.by_subject(iri("node:1")), (self.a,))

    def test_object_reverse_index(self):
        self.assertEqual(self.r.by_object(iri("radio:1")), (self.a,))

    def test_predicate_index(self):
        self.assertEqual(self.r.by_predicate(iri("supports")), (self.b,))

    def test_typed_literal_is_preserved(self):
        self.assertEqual(self.r.by_object(literal("reported-online")), (self.c,))

    def test_bounded_graph_walk(self):
        self.assertEqual(len(self.r.walk(iri("node:1"), max_depth=3, max_nodes=4)), 4)
        with self.assertRaises(RegistryError):
            self.r.walk(iri("node:1"), max_depth=3, max_nodes=2)

    def test_revoke_is_append_only_and_removed_from_active_indexes(self):
        event = self.r.revoke("a2", "operator", 20, "stale evidence")
        self.assertEqual(event.event, "revoked")
        self.assertEqual(self.r.by_subject(iri("radio:1")), ())
        self.assertEqual(self.r.by_subject(iri("radio:1"), include_inactive=True), (self.b,))
        self.assertEqual(len(self.r.assertions), 3)
        self.assertEqual(len(self.r.events), 1)

    def test_duplicate_assertion_id_rejected(self):
        with self.assertRaises(RegistryError): self.r.add(self.a)

    def test_capacity_is_bounded(self):
        r = SemanticRelationshipRegistry(max_assertions=1)
        r.add(self.a)
        with self.assertRaises(RegistryError): r.add(self.b)

    def test_indexes_rebuild_from_canonical_assertions(self):
        before = self.r.assertions
        self.r.rebuild_indexes()
        self.assertEqual(self.r.assertions, before)
        self.assertEqual(self.r.by_object(iri("radio:1")), (self.a,))

    def test_assertion_provenance_is_required(self):
        bad = Assertion("bad", iri("s"), iri("p"), iri("o"),
                        Provenance("", 1, "source", "srr/1"))
        with self.assertRaises(ValueError): self.r.add(bad)

if __name__ == "__main__": unittest.main()
