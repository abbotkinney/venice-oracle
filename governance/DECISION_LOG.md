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


## D-0004 — One-time owner exception for Venice Oracle foundation PR #1
- **Date:** 2026-12-09
- **Status:** Owner-authorized, narrowly scoped exception
- **Decision:** AbbotKinney, repository owner, authorizes a one-time exception to the independent-review requirement for PR #1 only, allowing the owner-approved change set to be merged without representing that an independent review occurred.
- **Scope:** abbotkinney/venice-oracle PR #1, branch governance/oracle-0.1.1, reviewed head 1f0070b5daad79ec8804bff768f062981b19d51a. Any change to the PR head invalidates this exception and requires a fresh owner decision.
- **Basis:** Explicit owner instruction in the project conversation, including confirmation that AbbotKinney owns the repository and direction to proceed with the merge.
- **Compensating evidence:** GitHub Actions run 48432059374 completed successfully; python-prototypes and governance-files both passed. GitHub reported the PR mergeable. The change set contains 24 paths and 2,083 additions; no deployment is included.
- **Risk / limitation:** No independent review submission exists. Passing CI is not a substitute for semantic, security, or governance review. This exception does not certify the Web4 adapter as production interoperable, does not ratify all proposed Oracle governance documents, and does not authorize deployment.
- **Future rule:** The active handoff's independent-review requirement remains unchanged for all other PRs. This is not a general self-merge permission.

## D-0005 — Post-merge owner ratification of PR #1 exact merged change set
- **Date:** 2026-12-09
- **Status:** Owner-authorized post-merge ratification; narrowly scoped to the already-merged PR #1 change set.
- **Decision:** AbbotKinney, repository owner, explicitly authorizes this supplemental record to ratify the exact change set that GitHub reports as merged in PR #1. This is a post-merge correction to the governance record; it does not retroactively make D-0004's mismatched reviewed-head SHA accurate or claim that D-0004's stated pre-merge condition was satisfied.
- **Scope:** `abbotkinney/venice-oracle`, PR #1, base `main`, source branch `governance/oracle-0.1.1`; actual PR head at merge: `ff06778b9e8f8190a09bdbbf05998521517dfa79`; merge commit: `42fbd4cce18f8823972bccc3332659fe5412668b`.
- **Authority and actor evidence:** GitHub records `abbotkinney` as the merger; the repository collaborator-permission check returned `admin`. This establishes platform account attribution and repository permission, not which person physically operated the client.
- **Verification evidence:** GitHub Actions run `48432059374` completed successfully. The `python-prototypes` job passed adapter unit tests and Python compilation; the `governance-files` job passed required-file checks. PR #1 is closed and merged as of 2026-12-09T23:42:07Z.
- **Independent review:** None recorded. This remains an owner-authorized exception/ratification, not an independent review. CI success is not a substitute for semantic, security, or governance review.
- **Reason for correction:** D-0004 names head `1f0070b5daad79ec8804bff768f062981b19d51a`, while the actual merged PR head was `ff06778b9e8f8190a09bdbbf05998521517dfa79`. Because D-0004 explicitly says a head change invalidates its exception, this decision records the exact merged head separately and transparently.
- **Limitations:** This ratifies only the historical merge of PR #1. It does not ratify every proposed governance policy in the repository, certify production interoperability or security, authorize deployment, or alter the independent-review requirement for future PRs.
- **Future rule:** Every consequential action must have a linked authorization/decision record and a separate append-only event record containing the actual actor, authority basis, exact object/commit, timestamp, verification evidence, review status, and deployment status. A decision is not proof of execution; a platform event is not proof of governance compliance.

