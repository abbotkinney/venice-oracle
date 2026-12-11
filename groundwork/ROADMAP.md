# Proposed Oracle roadmap

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Planning posture:** incremental, testable, reversible.

| Phase | Outcome | Acceptance evidence | State |
|---|---|---|---|
| 0 — Foundation | Governance docs, source authority, registry, decision/assertion contracts, audit ledger | Exact source checks; Markdown/schema checks; independent review | in progress |
| 1 — Local read model | Read-only registry API and local data store, export/import, health endpoint | Offline tests, migration tests, backup/restore | proposed |
| 2 — Evidence graph | Typed assertion records, provenance, bounded reverse lookup and rebuildable indexes | Golden RDF/JSON-LD fixtures, traversal budgets, deterministic rebuild | proposed |
| 3 — Machine HR | MCP/resource discovery intake and safe capability interviews | Synthetic tests, permission isolation, reproducible reports | proposed |
| 4 — Decision adapter | Versioned policy interface, R6 mapping, explainable decisions, receipts | Cross-engine fixtures, default-Allow negatives, stale/revoked tests | prototype |
| 5 — Federation | Peer handshake, scoped sync, conflict handling, leave/revoke | Ed25519 pinned-peer handshake; persisted peer pins and revocation; two-node HTTP exchange; namespace/replay/conflict/revocation/partition tests | prototype (Oracle 0.4; CI runner, independent review, CHIRP carrier, and production gates remain) |
| 6 — Operator workspace | Dashboard and wireframe realization | Accessibility, offline mode, role-scoped views | wireframe |
| 7 — Repair orchestration | Authorized repair planning, deterministic rebuilds, rollback | Fault injection, resource budgets, before/after verification | proposed |

## Delivery rules

- Each phase is independently useful and can be stopped without breaking prior phases.
- Keep one integration branch for this foundation until merged; avoid parallel competing branches.
- No live deployment as part of documentation/prototype work.
- Do not add Web4 runtime dependencies until pinned API, test vectors, security review and license review pass.
- Preserve existing protocol compatibility and project ownership.
- Mark planned work as proposed; do not claim unimplemented services exist.


## Oracle 0.4 status note

The Oracle 0.4 feature branch consolidates the PR #2 assertion-envelope
persistence model with the Kernel-facing SRR contract from PR #6. The latter
is now a compatibility facade over the same store, not a second SQLite
registry. The first two-node federation runtime and its software acceptance
tests are in `prototypes/federation/`. This is prototype evidence only:
production key custody, independent network interoperability, pagination,
continuous sync, conflict adjudication, TLS deployment and owner ratification
remain open gates.


## CHIRP integration gate

Oracle owns federation semantics and signed bundles. RP13E owns the CHIRP and R-LINK wire/transport layer. The adapter contract is defined in [RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md](RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md). The current CHIRP v2 control codec has no generic application-payload/federation-sync carrier, so Oracle's signed assertion bundle cannot yet be mapped without a protocol extension. No existing CHIRP kind is overloaded. The adapter remains blocked pending the RP13E contract extension and cross-repository integration tests.
