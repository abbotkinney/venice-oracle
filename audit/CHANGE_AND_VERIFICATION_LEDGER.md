# Change and Verification Ledger

**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

Use this ledger for consequential governance changes and verification milestones. Git commits and PRs remain the detailed implementation record.

## Entry template
### YYYY-MM-DD — Short description
- **Record / project:**
- **Change type:** proposed | implemented | reviewed | merged | deployed | verified
- **Source / commit / PR:**
- **Changed paths:**
- **Checks performed:**
- **Results:** passed | failed | not run
- **Independent review:**
- **Approval:**
- **Limitations / follow-up:**

## 2026-12-09 — Oracle 0.1.1 foundation prepared
- **Record / project:** Venice Oracle
- **Change type:** Implemented on feature branch; draft PR opened.
- **Branch:** governance/oracle-0.1.1
- **PR:** https://github.com/abbotkinney/venice-oracle/pull/1
- **Head commit at foundation entry:** 32a5fad066e3d239c645fa8d34bcb779d6207ef2
- **Changed paths:** README; AI handoff; system-of-record policy; project registry; decision log; agent capability assessment; resource/MCP registry; this verification ledger.
- **Checks performed:** Repository visibility and base branch inspected; PR changed-file list fetched and confirmed eight paths; PR metadata fetched.
- **Results:** PR was open, draft, unmerged, and reported mergeable at the time of inspection. Automated Markdown lint/schema tests were not run.
- **Independent review:** Not completed at foundation entry.
- **Approval:** Owner ratification pending.
- **Limitations:** No API, database, dashboard, live service, or external MCP resource implemented or approved.

## 2026-12-09 — Assertion and governance decision contracts added
- **Record / project:** Venice Oracle governance contracts
- **Change type:** Implemented as proposed documentation on the existing feature branch.
- **Branch:** governance/oracle-0.1.1
- **PR:** https://github.com/abbotkinney/venice-oracle/pull/1
- **Changed paths:**
  - governance/ASSERTION_ENVELOPE.md
  - governance/GOVERNANCE_DECISION_RECORD.md
  - README.md
  - audit/CHANGE_AND_VERIFICATION_LEDGER.md
- **Contract commit SHAs:** 1e39c8ac9ce2d86d0d7b8bd8c807f7a80e87eeb7; 9d2a47a75e095099427a1d5e5478fbedae4e7d1d
- **Checks performed:** Confirmed both new files were created on the feature branch; fetched current README and ledger before sequential updates. Final PR changed-file list and CI have not yet been rechecked.
- **Results:** Documentation changes committed; automated Markdown/schema tests not run.
- **Independent review:** Pending.
- **Approval:** Owner ratification pending; contracts remain proposed and do not authorize production privileges or protocol changes.
- **Limitations / follow-up:** Review canonical JSON profile, issuer/key model, policy versioning, offline revocation semantics, and schema fixtures before implementation. No runtime service, cryptographic verifier, or token issuer implemented.

## 2026-12-09 — Restore authoritative v0.1.1 source policies
- **Record / project:** Venice Oracle; imported AI client handoff and System of Record policy.
- **Change type:** Implemented on the existing feature branch; independent review pending.
- **Source documents:** Library exports `HANDOFF_FOR_AI_CLIENTS_v0.1.1.md` and `SYSTEM_OF_RECORD_v0.1.1.md`, both dated 2026-12-09, version 0.1.1.
- **Changed paths:** `governance/HANDOFF_FOR_AI_CLIENTS.md`, `governance/SYSTEM_OF_RECORD.md`, `README.md`, `audit/CHANGE_AND_VERIFICATION_LEDGER.md`.
- **Changes:** Replaced abbreviated rewrites with the complete source policy text; restored the source statuses `Active handoff` and `Active policy`; preserved the AI implementation/delivery rules, approval boundaries, dated-priority rule, canonical-record workflow, security visibility classes, proposed API contract, and offline synchronization model. Clarified that Oracle-specific additions remain proposed.
- **Source comparison:** The two GitHub policy files were fetched after update and visually checked against the complete materialized Library source documents; their complete contents and headings match.
- **Checks performed:** GitHub contents API writes succeeded; post-write fetch returned the expected complete documents and updated blob SHAs. Automated Markdown lint/schema tests not run.
- **Independent review:** Pending; no review submissions are currently recorded on PR #1.
- **Approval:** Owner authorized correction and requested merge; merge remains gated on the independent review required by the handoff.
- **Limitations / follow-up:** Re-fetch the full PR diff, run available checks, obtain independent review, then merge only if approved and mergeable. No deployment performed.


## 2026-12-09 — Web4 integration assessment and R6 adapter prototype
- **Record / project:** Venice Oracle Web4 integration evaluation.
- **Change type:** Assessment and experimental prototype implemented on the existing feature branch.
- **Branch:** governance/oracle-0.1.1
- **PR:** https://github.com/abbotkinney/venice-oracle/pull/1
- **Changed paths:**
  - governance/WEB4_INTEGRATION_ASSESSMENT.md
  - prototypes/web4_adapter/venice_web4_adapter.py
  - prototypes/web4_adapter/test_venice_web4_adapter.py
  - prototypes/web4_adapter/README.md
  - README.md
  - audit/CHANGE_AND_VERIFICATION_LEDGER.md
- **Changes:** Recorded selective Web4 integration posture; separated fast machine plane from governance/identity/repair plane; documented authority, node tiering, SRR/MRH/L-Web boundaries, default-Allow hazard, licensing/maturity checks, repair workflow, and adoption gates. Added a dependency-free Python adapter mapping Oracle Governance Decision Records to an R6-shaped request and normalizing policy results.
- **Adapter safeguards:** Trusted role context is required; requester_type is not authority; unmatched consequential Allow defers; low-risk unmatched Allow requires an explicit allowlist; Deny is preserved; Warn/Escalate defer; no production capability is issued and no cryptographic verification is claimed.
- **Checks performed:** Fetched the committed adapter and test sources from the feature branch; executed the same source and test suite in an isolated temporary directory with Python's standard-library unittest runner. Ten tests passed, including mapping, trusted-role enforcement, policy provenance validation, Deny/Warn/Escalate handling, default-Allow guard, and explicit low-risk allowlisting. GitHub branch file list confirms all six changed paths in this milestone are present.
- **Results:** 10/10 local adapter tests passed. This does not test a live Web4 evaluator, cryptographic verification, or GitHub Actions/CI.
- **Independent review:** Pending.
- **Approval:** Owner ratification pending. No Web4 dependency adopted; no production integration or deployment authorized.
- **PR state at final check:** PR #1 is open, draft, and unmerged. GitHub currently reports `mergeable=false`; branch comparison shows 26 commits ahead and 0 behind `main`. The mergeability flag has not been diagnosed; do not merge until independently reviewed and that state is understood.
- **Limitations / follow-up:** The local test run used the committed adapter and test logic in an isolated standard-library harness; GitHub Actions/CI and live Web4 evaluator interoperability were not tested. Pin upstream Web4 commit/package versions and review licensing before any code dependency or interoperability claim.


## 2026-12-09 — Consolidated Oracle operating model, wireframes and groundwork
- **Record / project:** Venice Oracle foundation.
- **Change type:** Implemented on the single integration branch; CI verified; independent review pending.
- **Branch / PR:** `governance/oracle-0.1.1` → PR #1.
- **Changed paths added:** `.github/workflows/oracle-checks.yml`; `governance/ORACLE_OPERATING_MODEL.md`; `wireframes/README.md`; `wireframes/MAIN_ORACLE_WORKSPACE.md`; `wireframes/SYSTEM_FLOW.md`; `groundwork/README.md`; `groundwork/ORACLE_VISION_AND_RESEARCH_MAP.md`; `groundwork/FEDERATION_AND_GOVERNANCE.md`; `groundwork/EVIDENCE_AND_MODEL_EVALUATION.md`; `groundwork/ROADMAP.md`; plus README navigation.
- **Design decisions:** One integration branch; fast/local plane remains independent of Oracle; governance and federation are separate; Web4 concepts are selectively mapped rather than adopted wholesale; no global trust score; uncertainty, disagreement, freshness, provenance, and correction history are first-class; proposals remain visibly non-ratified.
- **Checks performed:** GitHub Actions PR run 48431962616 completed successfully. Both jobs passed: required governance files present; Python adapter unit tests and compileall. The same 10 adapter tests were also run in a local isolated Python 3.12-compatible environment and passed.
- **Repository state:** PR contains 24 changed paths, 38 commits ahead and 0 behind main; GitHub reports mergeable=true at this check. No other open PRs were returned by the repository-scoped search.
- **Independent review:** No review submissions or review threads recorded at this check. Do not self-approve or bypass the independent review gate.
- **Approval:** Owner explicitly authorized implementation and requested eventual merge. No deployment authorization inferred.
- **Limitations / follow-up:** The wireframes and roadmap are design groundwork, not a deployed dashboard or runtime. Adapter tests do not establish live Web4 interoperability, cryptographic verification, or production authorization. Obtain independent review, address findings, rerun checks, then merge if approved. No deployment performed.


## 2026-12-09 — One-time owner exception and merge authorization for PR #1
- **Record / project:** Venice Oracle 0.1.1 foundation.
- **Change type:** Owner-authorized approval exception; merge attempt follows recorded decision.
- **Authority:** AbbotKinney, repository owner, explicitly authorized this one-time exception and requested that work proceed.
- **Scope:** PR #1, governance/oracle-0.1.1, exact pre-exception head 1f0070b5daad79ec8804bff768f062981b19d51a.
- **Independent review:** Not completed; no formal review submissions were present. This is recorded as an owner exception, not independent review.
- **Checks:** GitHub Actions run 48432059374 succeeded; both python-prototypes and governance-files jobs passed. GitHub reported mergeable=true. PR was open, non-draft, 24 changed files, 2,083 additions, 1 deletion.
- **Risk controls:** Exception applies only to this PR and exact head. Future PRs retain independent review. No deployment, DNS, firewall, VPN, or live network changes are authorized.
- **Status:** Merge pending verification of this exception commit and the resulting CI/head state.

## 2026-12-09 — PR #1 merge event verified and governance record corrected
- **Record / project:** Venice Oracle 0.1.1 foundation.
- **Change type:** Merged; platform event verified; governance record corrected by D-0005.
- **Authorization:** D-0004 recorded a one-time owner exception against head `1f0070b5daad79ec8804bff768f062981b19d51a`. The actual merged head differed; D-0005 records the owner's post-merge ratification of the exact merged change set without rewriting D-0004.
- **Source / commit / PR:** [PR #1](https://github.com/abbotkinney/venice-oracle/pull/1); actual PR head at merge `ff06778b9e8f8190a09bdbbf05998521517dfa79`; merge commit `42fbd4cce18f8823972bccc3332659fe5412668b`.
- **Platform event:** GitHub reports PR #1 merged at `2026-12-09T23:42:07Z`; merger account `abbotkinney`. Repository permission lookup returned `admin`. This is account-level platform attribution, not evidence of the physical operator.
- **Checks performed:** GitHub Actions run `48432059374`; `python-prototypes` passed adapter unit tests and Python compilation; `governance-files` passed required-file checks.
- **Results:** Both jobs passed. No deployment was performed.
- **Independent review:** None recorded. The merge was owner-authorized and is not represented as independently reviewed.
- **Correction / historical accuracy:** Earlier ledger entries describing PR #1 as open, draft, unmerged, or awaiting merge are time-of-check snapshots and are superseded by this verified event entry. They are retained as historical records, not current status. The D-0004 head mismatch is explicitly disclosed and addressed by D-0005.
- **Limitations / follow-up:** This event does not ratify all proposed Oracle governance documents, certify production readiness, or authorize deployment. Future consequential actions require linked decision and event records. Future PRs retain the independent-review requirement unless separately and explicitly excepted.

## 2026-12-09 — Governance event and authority contracts; first runtime boundary
- **Record / project:** Venice Oracle governance and execution model.
- **Change type:** Implemented on feature branch; CI and independent review pending.
- **Branch:** `governance/event-authority-contracts`.
- **New files:** `governance/GOVERNANCE_EVENT_RECORD.md`, `governance/AUTHORITY_REGISTRY.md`, `governance/EXECUTION_BOUNDARIES.md`, `schemas/governance-event.schema.json`, `schemas/authority-grant.schema.json`, `tests/test_governance_contracts.py`.
- **Updated files:** `README.md`, `groundwork/ROADMAP.md`, `.github/workflows/oracle-checks.yml`.
- **Design:** Separates decision receipts, observed governance events, execution receipts, and operational logs. Defines event evidence, actor-versus-human distinction, source references, review/deployment separation, append-only application behavior, corrections, and idempotency expectations. Defines scoped, time-bounded, revocable authority grants and deny-by-default authorization checks.
- **First runtime boundary:** Proposed Registry Steward may read approved registry metadata, probe explicitly allowlisted endpoints, run synthetic fixtures, and append draft observations to Oracle-owned storage. It cannot mutate external systems, promote its own evidence, merge, deploy, change credentials, or grant authority. No runtime service principal or live capability has been created.
- **Checks added:** CI now checks contract file presence and runs standard-library structural tests for both JSON Schemas and required governance documents. CI result for this branch is pending at ledger-write time.
- **Approval / status:** Owner authorized implementation of these contracts. The contracts and role design remain proposed pending review and owner ratification; this branch is not merged.
- **Limitations / follow-up:** Structural tests do not replace full JSON Schema validation or security review. Next implement the offline fixture-only Registry Steward, fail-closed authorization evaluator, and local draft evidence store. No deployment or external write authority.


## 2026-12-11 — Oracle federation foundation and local status view

- **Record / project:** Venice Oracle federation runtime, authority integration, and operator status view.
- **Change type:** Implemented on the existing PR #3 integration branch; review and current CI verification pending.
- **Branch / PR:** governance/event-authority-contracts; PR #3.
- **Runtime files:** venice_oracle/federation.py, venice_oracle/server.py, venice_oracle/__init__.py, requirements.txt.
- **Tests:** tests/test_federation_runtime.py; Ed25519 signed two-node exchange, persistent SQLite assertions, reverse-object lookup, idempotent replay, tampered signature rejection, peer/key lifecycle, exact namespace grant revocation, local read-only status API, and governance-event schema validation.
- **Dashboard:** dashboard/index.html; static read-only status view for peer state, grant state, record counts, and recent lifecycle events. The local server binds only to loopback and exposes GET-only status/health routes.
- **Governance linkage:** runtime lifecycle events now use the governance event envelope and the schema vocabulary includes peer, federation, membership, assertion, and authority lifecycle events. Grants remain exact-principal/action/namespace and time-bounded; local grant creation is an owner-controlled operation.
- **Architecture:** Oracle owns persistent federation records and authority. R-LINK/CHIRP remains transport only. Incoming signed bundles require an approved peer key, active federation membership at both ends, an exact namespace import grant, signature verification, and content-digest validation.
- **Limitations:** no public enrollment, remote write API, key rotation, distributed consensus, signed revocation/tombstone exchange, complete sync cursor recovery, production deployment, or privileged external action. The status page is local-only.
- **Verification:** GitHub Actions run 48701926922 reported both jobs failed, but the connector exposed no step annotations or logs; exact failure cause is not established. A clean passing run is required before merge. Earlier PR #3 run 48439697652 passed only the original contract-only head and does not verify these new runtime changes.
- **Merge status:** not merged. Do not merge until current-head checks pass and review is complete.

## 2026-12-11 — Federation identity and authority hardening

- **Change:** Assertion records now carry an Ed25519 origin signature in addition to the signed transport bundle. Receivers verify the origin peer against their own active trusted-key registry, preserving the originating node's identity when records are relayed.
- **Authority:** Sender-side export and receiver-side import use separate exact namespace grants. Runtime events record the grant ID used for assertion writes, exports, and imports. Grant validity is evaluated using timezone-aware timestamps.
- **Status page:** Dashboard now reports federation records, memberships, enrolled peer state, authority grants, and per-peer namespace sync receipts. Peer enrollment state is explicitly not represented as live reachability.
- **Latest verification:** Actions runs 48702896880, 48702900575, 48703092989, 48703053951, 48703102093, and 48703125543 reported failure. Their jobs were created but expose empty step lists, runner ID 0, and no downloadable logs through the connected GitHub interface. These results do not establish a source-code test failure or a passing test. The account/repository Actions runner availability or exact platform-side reason must be checked in GitHub Actions.
- **Merge gate:** Current-head tests remain unverified. PR #3 is not merged; do not merge until a real runner executes both jobs successfully and independent review is recorded.

## 2026-12-11 — Owner-bound grants and origin-preserving federation

- **Authority contract connection:** OracleStore now requires a configured local owner principal for grant creation and revocation. Grants include issuer authority evidence, grant evidence, exact resource/action scope, timezone-aware validity, non-delegation defaults, and a persisted revocation reference. Each grant is validated against schemas/authority-grant.schema.json before insertion.
- **Execution enforcement:** Assertion append requires a matching active namespace grant and the local active node identity. Federation export requires a separate local export grant; import requires an inbound grant for the sending peer. Expired, revoked, wrong-namespace, untrusted, or non-member peers fail closed.
- **Identity preservation:** Each assertion is signed by its origin node. The transport bundle is also signed by the sender. Receivers verify the bundle signer and original assertion signer against locally approved active public keys before storing the record.
- **Audit:** Lifecycle records follow schemas/governance-event.schema.json and carry the grant ID for assertion append, bundle export, and replicated assertion events. Tests validate the generated event envelopes and persisted grant records.
- **Dashboard:** The loopback-only read-only page now shows counts, peer enrollment state, federation/membership records, namespace sync receipts, authority grants, and recent lifecycle events. It does not claim that an enrolled peer is currently online.
- **Current head:** f7c5fe2f7475981f914d2a2831541b8ed79d64b1 on PR #3.
- **CI:** Actions runs 48704124795 (push) and 48704133014 (pull_request) both report failure before any job steps are exposed. Job step lists are empty, runner ID is 0, and job-log downloads return 404 through the connected GitHub interface. This is a runner/platform blocker of unknown cause, not a verified code-test failure and not a passing run.
- **Merge status:** PR #3 remains open and unmerged. Do not merge until current-head jobs actually execute and pass and independent review is recorded.

## 2026-12-11 — Current Oracle integration gate

- **PR #3 head:** c8b8b3efaf36d83dd14f127b13d6887ec82858c7; PR is GitHub-mergeable against main, but is not merge-ready.
- **Latest check:** Actions run 48704403451 on the current head failed with both jobs exposing no steps and no job logs. This remains a runner/platform blocker; source tests have not been executed by that run.
- **Decision:** Do not merge until CI actually executes and passes on the current head and the required independent review is recorded.
