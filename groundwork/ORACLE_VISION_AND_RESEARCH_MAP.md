# Oracle vision and research map

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## North star

Build a practical, federated coordination and governance system that helps humans, AI models, agents, programs, services, devices and communities work together with evidence and bounded authority. It should learn from working models without treating any model, standard, operator, or Oracle instance as infallible.

The Oracle is a **coordination and evidence layer**, not a universal brain, mandatory central server, global identity authority, or source of truth for every project.

## What the Oracle should eventually do

1. Maintain a cross-project index of repositories, specifications, services, agents, tools, namespaces, owners and current evidence.
2. Track assertions with source, author/issuer, timestamp, version, scope, confidence basis, validity, and correction/supersession history.
3. Represent typed relationships and support bounded incoming/outgoing graph queries.
4. Discover candidate MCP servers and other resources, then interview them using safe, repeatable capability tests.
5. Match work to demonstrated capabilities and explicit authority, not marketing claims or model popularity.
6. Evaluate decisions using policy versions, scoped roles, delegations, constraints and evidence.
7. Preserve decision and execution receipts so actions can be reconstructed and audited.
8. Support local-first operation, offline verification, queued synchronization and federation between independently governed nodes.
9. Detect stale, contradictory, missing or low-quality evidence and route it to repair or human review.
10. Learn from successful and failed model/tool runs through reproducible benchmarks and calibrated capability records.

## Architectural boundaries

- Oracle records do not replace authoritative project code or protocol specifications.
- Oracle does not alter RP-13/RP-13E formats or opcodes.
- L-Web resource semantics, SRR assertion authority, BeachBoard event semantics and project-specific repositories remain distinct.
- Local low-risk operations should not require a live Oracle connection.
- No trust tensor, reputation score, model label or successful benchmark alone grants permission.
- The system must allow multiple models and policy engines to disagree; disagreement is a first-class result.

## Research tracks

| Track | Research question | Initial artifact |
|---|---|---|
| Identity lineage | How do principals, devices, keys and delegated roles remain attributable across rotation/recovery? | LCT-style mapping and issuer profile |
| Typed semantic graph | How can typed RDF relationships be queried without confusing vocabulary or scope? | Namespace-aware mapping and bounded traversal |
| Evidence and trust | How should task-specific demonstrated capability be represented without a global score? | Evidence ledger and capability profile |
| Policy and decisions | How can different policy engines produce explainable, comparable decisions? | R6 adapter contract and shared fixtures |
| Federation | How do autonomous peers negotiate trust, schemas, policy, sync and exit? | Peer handshake and federation record |
| Machine HR | How do we safely discover, test and match MCPs/agents/resources to tasks? | Interview protocol and test catalog |
| Self-repair | How can derived indexes and services recover without rewriting authoritative data? | Repair plan, authorization and receipt |
| Observability | How do we know health, freshness, drift, failure and benchmark quality? | Health and evidence dashboard model |

## Research principles

- Prefer standards and working reference implementations over speculative reinvention, but verify maturity and licensing.
- Separate normative requirements from implementation examples and research hypotheses.
- Pin versions and commit hashes for reproducibility.
- Keep a compatibility matrix and negative test vectors.
- Build adapters at boundaries; do not couple the fast local plane to a large governance runtime.
- Publish failures, limitations and unsupported cases alongside successes.
- A prototype can be useful before it is production-ready, if its boundary is explicit.
