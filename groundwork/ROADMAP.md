# Proposed Oracle roadmap

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Planning posture:** incremental, testable, reversible.

| Phase | Outcome | Acceptance evidence | State |
|---|---|---|---|
| 0 — Foundation | Governance docs, source authority, registry, decision/assertion contracts, event/authority contracts, audit ledger | Exact source checks; JSON schema structure tests; independent review | in progress — contracts on feature branch |
| 1 — Local read model | Local fixture registry, fail-closed grant evaluator, synthetic interview runner, draft evidence/event store, CLI | Offline tests, grant-boundary negatives, replay/idempotency tests, reproducible local run | implemented as prototype on stacked branch; review pending |
| 2 — Registered-resource observer | Explicitly allowlisted metadata/health probes with bounded transport and no credentials | Allowlist, redirect, timeout, response-size, rate-limit and no-mutation tests | proposed — not implemented |
| 3 — Machine HR | MCP/resource discovery intake and safe capability interviews; starts with fixture-only Registry Steward | Synthetic tests, permission isolation, reproducible reports | fixture-only foundation implemented |
| 4 — Decision adapter | Versioned policy interface, R6 mapping, explainable decisions, receipts | Cross-engine fixtures, default-Allow negatives, stale/revoked tests | prototype |
| 5 — Federation | Peer handshake, scoped sync, conflict handling, leave/revoke | Multi-node tests, partition/replay/downgrade tests | proposed |
| 6 — Operator workspace | Dashboard and wireframe realization | Accessibility, offline mode, role-scoped views | wireframe |
| 7 — Repair orchestration | Authorized repair planning, deterministic rebuilds, rollback | Fault injection, resource budgets, before/after verification | proposed |

## Delivery rules

- Each phase is independently useful and can be stopped without breaking prior phases.
- No live deployment as part of documentation/prototype work.
- Do not add Web4 runtime dependencies until pinned API, test vectors, security review and license review pass.
- Preserve existing protocol compatibility and project ownership.
- Mark planned work as proposed; do not claim unimplemented services exist.
- Stage 1 network observation remains separate from this offline-only release and requires its own review and explicit authority.
