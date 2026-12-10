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


## Persistent SQLite registry and read-only API

`sqlite_registry.py` provides persistent assertions, separate lifecycle state, append-only lifecycle events, and SQLite indexes for subject, object and predicate. SQLite triggers prevent update/delete of canonical assertions and lifecycle events. WAL mode and FULL synchronous commits are enabled.

Run the API from this directory:

```sh
python server.py --db ./venice-srr.sqlite --host 127.0.0.1 --port 8765
```

Read-only endpoints:
- `GET /healthz`
- `GET /v1/srr/subject?kind=iri&value=node%3A1&limit=50`
- `GET /v1/srr/object?kind=iri&value=radio%3A1&limit=50`
- `GET /v1/srr/predicate?kind=iri&value=provides&limit=50`

The API binds to loopback by default and has no write routes. Assertions are ingested through the local registry interface, not through an unauthenticated HTTP write endpoint. The response term encoding is compatible with Rust serde's externally-tagged `SrrTerm` enum.

Run all in-memory and SQLite tests:

```sh
python -m unittest -v
```
