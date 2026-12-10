# Proposed Oracle roadmap

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Planning posture:** incremental, testable, reversible.

| Phase | Outcome | Acceptance evidence | State |
|---|---|---|---|
| 0 — Foundation | Governance docs, source authority, registry, decision/assertion contracts, event/authority contracts, audit ledger | Exact source checks; JSON schema structure tests; independent review | in progress — contracts on feature branch |
| 1 — Local read model | Read-only registry API and local data store, export/import, health endpoint; first Registry Steward runtime | Offline tests, fail-closed authorization, allowlist tests, migration tests, backup/restore | proposed — next executable milestone |
| 2 — Evidence graph | Typed assertion records, provenance, bounded reverse lookup and rebuildable indexes | Golden RDF/JSON-LD fixtures, traversal budgets, deterministic rebuild | proposed |
| 3 — Machine HR | MCP/resource discovery intake and safe capability interviews; begins with fixture-only Registry Steward tests | Synthetic tests, permission isolation, reproducible reports | proposed |
| 4 — Decision adapter | Versioned policy interface, R6 mapping, explainable decisions, receipts | Cross-engine fixtures, default-Allow negatives, stale/revoked tests | prototype |
| 5 — Federation | Peer handshake, scoped sync, conflict handling, leave/revoke | Multi-node tests, partition/replay/downgrade tests | proposed |
| 6 — Operator workspace | Dashboard and wireframe realization | Accessibility, offline mode, role-scoped views | wireframe |
| 7 — Repair orchestration | Authorized repair planning, deterministic rebuilds, rollback | Fault injection, resource budgets, before/after verification | proposed |

## Delivery rules

- Each phase is independently useful and can be stopped without breaking prior phases.
- Keep one integration branch for this foundation until merged; avoid parallel competing branches.
- No live deployment as part of documentation/prototype work.
- Do not add Web4 runtime dependencies until pinned API, test vectors, security review and license review pass.
- Preserve existing protocol compatibility and project ownership.
- Mark planned work as proposed; do not claim unimplemented services exist.
