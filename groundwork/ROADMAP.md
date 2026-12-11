# Proposed Oracle roadmap

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Planning posture:** incremental, testable, reversible.

| Phase | Outcome | Acceptance evidence | State |
|---|---|---|---|
| 0 — Foundation | Governance docs, source authority, registry, decision/assertion contracts, event/authority contracts, audit ledger | Exact source checks; JSON schema structure tests; independent review | in progress — contracts on feature branch |
| 1 — Local read model | Persistent SQLite Oracle store, typed assertions, reverse indexes, peer identity, authority grants, local read-only status API | Persistence, reverse lookup, deny-by-default grant checks, loopback-only API tests | implemented on PR #3 branch; CI pending |
| 2 — Evidence graph | Typed assertion records, provenance, bounded reverse lookup and rebuildable indexes | Golden RDF/JSON-LD fixtures, traversal budgets, deterministic rebuild | proposed |
| 3 — Machine HR | MCP/resource discovery intake and safe capability interviews; begins with fixture-only Registry Steward tests | Synthetic tests, permission isolation, reproducible reports | proposed |
| 4 — Decision adapter | Versioned policy interface, R6 mapping, explainable decisions, receipts | Cross-engine fixtures, default-Allow negatives, stale/revoked tests | prototype |
| 5 — Federation | Ed25519 peer identities, explicit peer approval, federation membership, signed namespace-scoped bundles, revocation | Two-node tests, signature tamper, replay, membership and grant revocation tests; tombstone/cursor work remains | foundation implemented on PR #3 branch; production gates open |
| 6 — Operator workspace | Read-only local status dashboard | Local API, loopback binding, GET-only behavior; accessibility and richer telemetry remain | initial status page implemented |
| 7 — Repair orchestration | Authorized repair planning, deterministic rebuilds, rollback | Fault injection, resource budgets, before/after verification | proposed |

## Delivery rules

- Each phase is independently useful and can be stopped without breaking prior phases.
- Keep one integration branch for this foundation until merged; avoid parallel competing branches.
- No live deployment as part of documentation/prototype work.
- Do not add Web4 runtime dependencies until pinned API, test vectors, security review and license review pass.
- Preserve existing protocol compatibility and project ownership.
- Mark planned work as proposed; do not claim unimplemented services exist.
