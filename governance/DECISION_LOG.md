# Governance Decision Log

**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

Append consequential cross-project decisions; do not rewrite history to make old decisions appear current.

## D-0001 — Establish Venice Oracle
- **Date:** 2026-12-09
- **Status:** Proposed for owner ratification
- **Decision:** Establish this repository as the cross-project governance, institutional-memory, registry, and coordination layer.
- **Rationale:** Shared context needs a durable home while project code and protocol specifications remain authoritative in their own repositories.
- **Constraints:** Oracle is not a runtime dependency for local Bridge/network operation. Start with docs and registries; do not assume API/database/dashboard.
- **Evidence:** Owner-directed creation of this repository and governance discussion.

## D-0002 — Separate implementation from canonical-record approval
- **Date:** 2026-12-09
- **Status:** Proposed for owner ratification
- **Decision:** Explicitly authorized AI tasks may be implemented on isolated branches through tests, fixes, commits, and PR updates. Canonical Oracle data still follows SYSTEM_OF_RECORD.md.
- **Rationale:** Shared-record approval must not accidentally prevent ordinary software implementation.
- **Constraints:** AI clients do not merge their own PRs; independent review remains required.

## D-0003 — Machine/resource capability assessment
- **Date:** 2026-12-09
- **Status:** Proposed concept; name and scope not ratified
- **Decision:** Develop a repeatable process to discover candidate agents, MCP servers, APIs, and tools; test capabilities; record verified strengths, limits, permissions, and operational status; and match resources to authorized tasks.
- **Rationale:** A machine/resource equivalent of HR should prevent assignments based on marketing claims or assumed capabilities.
- **Constraints:** Discovery is not authorization. Tests must be bounded and safe. Naming remains open.
