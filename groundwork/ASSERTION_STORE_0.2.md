# Oracle 0.2 groundwork — assertion store and reverse lookup

**Status:** IMPLEMENTED PROTOTYPE ON FEATURE BRANCH; NOT PRODUCTION; NOT RATIFIED

## Why this first
The governance foundation defines the assertion envelope and separates a claim from its provenance, verification, authority, and usability. A durable local store and exact reverse lookup make those concepts executable without prematurely introducing federation, cryptographic identity, or a global policy service.

## Data model
The envelope remains the portable record. SQLite stores immutable envelope JSON and canonical content digest; extracted namespace/graph and typed subject/predicate/object keys for indexes; and append-only lifecycle events. Current status is derived from the latest event. The triple is a query projection, not a replacement for the envelope.

## Query contract
- forward_lookup(subject, predicate?): outgoing edges.
- reverse_lookup(object, predicate?): incoming edges.
- find(subject?, predicate?, object?): exact conjunctive lookup.
- walk(start, direction, max_depth, max_results, max_work_units): bounded breadth-first traversal.

No fuzzy local-name matching, inference, or unbounded graph expansion.

## Safety and consistency
- Same assertion ID + same canonical content: idempotent replay.
- Same assertion ID + different content: reject.
- Lifecycle changes append events; original envelope remains unchanged.
- Caller must authenticate identity and enforce read/write permissions.
- No signatures are validated, no authority is inferred from reporter metadata, and no authorization is issued.
- Local SQLite is a node-local registry. Replication and conflict resolution are separate future work.

## Acceptance tests
Persistence, digest generation, typed-term separation, reverse/forward lookup, append-only lifecycle, validation failures, idempotent replay, ID collision rejection, and bounded traversal. CI runs these separately from the existing Web4 adapter tests.

## Next gates
1. Define canonical schema fixtures and compatibility tests against the Assertion Envelope.
2. Add a read-only HTTP API with bounded pagination and namespace authorization middleware.
3. Add export/import with deterministic conflict reporting and idempotent replay.
4. Add federation only after signed peer identity, namespace policy, and revocation behavior are specified.
5. Benchmark reverse lookup against a reference implementation; record dataset size, query shape, cold/warm latency, and memory.
