# Semantic Relationship Registry (SRR) prototype

This is a bounded, dependency-free SRR reference implementation. It stores typed subject-predicate-object assertions and provenance, with three rebuildable indexes:

1. subject → outgoing predicates and objects
2. object → incoming subjects and predicates (reverse lookup)
3. predicate → matching subject/object pairs

The append-only assertion collection is canonical. Indexes are derived. Revocation and supersession are lifecycle events; they do not erase historical assertions.

## Run

```sh
python -m unittest -v
```

## Safety and semantics

- A triple is an assertion, not proof that a resource exists, works, is reachable, or is authorized.
- Provenance records asserting principal, time, source reference, schema version and optional evidence digest.
- No signature verification, identity resolution, policy decision, federation, network API or execution is implemented here.
- Traversal is bounded by depth and node budget.
- LWeb owns resource resolution; Phonecian owns authority; Kernel owns execution.
