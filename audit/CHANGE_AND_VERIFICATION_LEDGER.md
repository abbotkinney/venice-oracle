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


## 2026-12-09 — Oracle 0.2 local assertion store and reverse lookup prototype
- **Record / project:** Venice Oracle assertion and relationship registry.
- **Change type:** Implemented on feature branch; automated verification passed.
- **Branch:** runtime/oracle-0.2-assertion-store
- **Changed paths:** prototypes/oracle_store/__init__.py; prototypes/oracle_store/store.py; prototypes/oracle_store/test_oracle_store.py; prototypes/oracle_store/oracle_api.py; prototypes/oracle_store/test_oracle_api.py; prototypes/oracle_store/README.md; groundwork/ASSERTION_STORE_0.2.md; README.md; .github/workflows/oracle-checks.yml.
- **Implementation:** Local SQLite persistence for complete assertion envelopes; canonical SHA-256 content digest; immutable assertion ID with idempotent replay; typed IRI/literal terms; namespace/graph-scoped subject/object/predicate indexes; exact forward and reverse lookup; append-only lifecycle events; bounded breadth-first traversal. Added an embeddable read-only WSGI API with public health endpoint, protected assertion reads, namespace-scoped incoming-edge lookup, injected trusted identity/authorization callbacks, deny-by-default behavior, and bounded limits.
- **Safety boundary:** Recording is not truth, verification, or authorization. No signature validation, identity resolution, policy evaluation, HTTP API, federation, or live integration. Traversal limits are enforced by the library.
- **Tests added:** 19 unit tests: 11 store tests covering persistence, digest, idempotency, ID collision, term typing, forward/reverse lookup, lifecycle append-only behavior, validation failures, and traversal limits; 8 API tests covering public health, deny-by-default identity, authorized reads, namespace denial, bounded reverse lookup, write rejection, and unknown paths.
- **CI:** GitHub Actions run 48434957305 completed successfully. The python-prototypes job passed all 10 Web4 adapter tests, all 19 Oracle store/API tests, and compileall; governance-files also passed. The run's PR merge ref included the store and read-only API code (head 1e3736d119812777937f7db598aace6e643c3733). A subsequent audit-only commit does not alter runtime code.
- **Review / approval:** Independent review required under the active handoff. No merge or deployment implied by this entry.


## 2026-12-10 — Oracle 0.4 federation foundation implemented on feature branch
- **Record / project:** Venice Oracle; canonical assertion store, Kernel SRR compatibility, and signed federation prototype.
- **Change type:** Implemented on draft PR; automated verification attempted but blocked before runner steps.
- **Source / PR:** [PR #10](https://github.com/abbotkinney/venice-oracle/pull/10), branch `feat/oracle-0.4-federation-mainline`; head at ledger update `9aaca6bfcdf22a4ddaaa3370522be715aa68d9a5`.
- **Reconciliation:** PR #2's full assertion-envelope SQLite store remains the sole canonical store. PR #6's Kernel-facing typed triple API is implemented as a compatibility facade and authenticated namespace-scoped read routes over that same store. The duplicate standalone SRR database is not retained. PR #9 was closed as superseded after the same change set was copied to a clean mainline-based branch; PR #2 and #6 remain open pending review of PR #10.
- **Changed paths:** `prototypes/oracle_store/` (immutable assertion/event triggers, terminal lifecycle guard, Kernel SRR read routes and tests); `prototypes/srr/` (canonical-store compatibility facade and tests); `prototypes/federation/` (Ed25519 peer descriptors, challenge/response, signed bundles, namespace and lifecycle scopes, replay/conflict handling, peer freshness, WSGI server and HTTP client, two-node tests); federation JSON schema and dependency; README, roadmap, groundwork and workflow updates.
- **Architecture boundary:** Oracle owns peer/namespace/federation records and provenance. RP13E/R-LINK remains transport/protocol and is not modified by this PR. Kernel/L-Web consumes scoped read contracts. Federation membership does not issue Phonecian leases, radio permissions, capabilities, or execution authority.
- **Checks configured:** Web4 adapter tests; Oracle assertion-store and API tests; Kernel SRR compatibility tests; two-node federation tests including HTTP exchange, replay, tamper, namespace scope, conflict preservation, revocation, partition recovery and freshness; federation schema JSON validation; Python compileall.
- **CI result:** GitHub Actions run `48694018557` was created for the feature-branch push. Both jobs (`python-prototypes` and `governance-files`) ended in failure with empty step lists and no downloadable job logs. The failed jobs were not executed on a runner; this is not evidence that the code tests passed or failed. Full automated verification remains pending a functioning Actions runner.
- **Independent review:** No PR #10 review submissions or inline review threads recorded at this entry.
- **Approval:** Owner ratification pending. PR #10 remains draft, unmerged, and undeployed.
- **Limitations:** Prototype only. No production key custody/HSM, automatic key rotation, trust-root distribution, distributed consensus/transactions, large-batch pagination, continuous sync scheduler, conflict adjudication workflow, rate limiting, production TLS termination, or deployment. Imported assertions remain claims, not authorization.


### Oracle 0.4 follow-up — bounded assertion schema and latest runner attempt
- **Additional hardening:** The canonical store now bounds graph identifiers, typed-term values, literal datatype/language metadata, evidence arrays and lifecycle reference arrays; IRI terms cannot carry literal metadata. Added negative tests for oversized terms and invalid typed literal metadata.
- **Exact code head before this ledger addendum:** `c3a638fe0f73dd19de137682e69fe43081d773f7`.
- **Latest CI attempt:** GitHub Actions run `48694511274` created on that head. Both jobs again completed with failure before any steps were allocated; job step arrays are empty and no log artifact exists. The federation and store test suites remain unexecuted in CI.
- **Independent checks:** The federation JSON schema was parsed successfully as JSON, and an isolated Ed25519 key-generation/sign/verify primitive smoke test passed. These checks do not substitute for the runtime or two-node suite.
- **Status:** No merge, deployment, key provisioning, or privilege activation.


## 2026-12-11 — Oracle 0.4 federation reconciliation and hardening
- **Record / project:** Venice Oracle canonical SRR, peer registry, and federation foundation.
- **Change type:** Additional implementation and contract hardening on draft PR #10; CI runner unavailable; independent owner/security review still pending.
- **Exact branch/head:** `feat/oracle-0.4-federation-mainline`, `63276f24f019712c5920739b8bb0f4db790057fe` at this ledger update.
- **SRR reconciliation:** PR #2's assertion-envelope store remains canonical. PR #6's typed Kernel SRR contract is a compatibility facade over that store. PR #2 and PR #6 were closed as superseded (not merged) with explicit comments directing review to PR #10.
- **Store query correctness:** Lifecycle-status filtering now occurs in SQLite before the query limit is applied. This prevents revoked/expired older rows from consuming the result limit and hiding later active relationships. Added tests for active rows beyond revoked/expired records, empty status filters, and invalid statuses.
- **Peer trust registry:** Operator-pinned peer ID, key ID, Ed25519 public key, publication namespace scope, lifecycle-revocation scope, and sticky revocation are now persisted in the canonical Oracle SQLite database. Peer pin/revocation events are append-only. Existing pins/scopes cannot be silently replaced by constructor configuration; revocation survives restart; no implicit trust restoration or key rotation is exposed.
- **Federation hardening:** Bounds peer key IDs, descriptor namespace/version arrays, rejects malformed trust config types, prunes expired handshake nonce rows, and adds tests for stale descriptors, revoked peers, invalid trust config, persisted replay rejection after restart, durable peer pinning/revocation, and anti-repin behavior.
- **API packaging:** Oracle assertion WSGI API now supports package import and direct execution.
- **CHIRP integration contract:** Added `groundwork/RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md`. It records that PR #23 CHIRP v2 kinds 1–7 are control semantics and do not define a generic application-payload carrier for Oracle's signed `assertion_bundle`. It forbids overloading rights/standing/descriptor messages and defines the required future versioned federation-sync carrier, session binding, payload bounds, and conformance tests. A coordination comment was posted on RP13E PR #23; no RP13E code or wire format was modified.
- **CI:** Venice Oracle workflow run `48695542535` on the pre-hardening head failed before any runner steps were allocated; both jobs returned empty step lists and no downloadable logs. GitHub Actions retry was requested and again produced no runner steps. The latest hardening head has not yet produced a verifiable successful CI run. No test pass is claimed for the new changes.
- **Branch state:** PR #10 remains draft, open, unmerged and undeployed. No production keys were provisioned. No external sync service, automatic scheduler, Phonecian lease, radio permission, public enrollment, or privileged operation was enabled.


## 2026-12-11 — Oracle 0.4 federation and authority integration consolidated

- **Project / source:** Venice Oracle; [PR #10](https://github.com/abbotkinney/venice-oracle/pull/10), branch `feat/oracle-0.4-federation-mainline`.
- **Exact implementation head before this ledger entry:** `4943b69c9f7fc307cf234921eec2cb5e8d671d33`.
- **Change type:** Expanded implementation and consolidation on one mainline-based draft PR. No merge or deployment.
- **Canonical records:** Kept the complete Oracle assertion-envelope SQLite store as the only assertion database. Kernel SRR remains a typed compatibility facade over that same store, including indexed reverse lookup; it is not a second registry.
- **Authority:** Added persistent schema-validated authority grants and governance events in the same SQLite database. Exact principal/action/resource matching; timezone-aware expiry; owner-only issuance/revocation; append-only event ledger; immutable grant scope and terminal revocation/expiry. The configured owner principal is a local bootstrap trust boundary, not cryptographic proof of the human operator.
- **Authority enforcement:** Persisted grants now gate SRR namespace reads, SRR writes, Oracle read API routes, node-bound assertion append, federation export/import, peer revocation, and lifecycle revocation. Direct low-level unsigned store inserts remain local-only and cannot be exported.
- **Identity and federation:** Added durable local Ed25519 identity pinning, remote key pins, pairwise federation agreement records, membership rows, and sticky revocation. Local key/scope changes fail closed.
- **Signed exchange:** Runtime validates the federation message JSON Schema; challenge/response expires after 60 seconds and is admission-bounded to 1,024 global pending challenges, 8 inbound per peer, and 4 outbound per peer. Transfer bundles are sender-signed; each assertion carries a separate origin-node signature that is preserved and verified across relays. Replay protection, idempotent duplicate handling, and conflict preservation remain in place.
- **Operator index:** Added a loopback-only, read-only dashboard at `dashboard/index.html`, served by `python -m prototypes.federation.status --db ./venice-oracle.sqlite --port 8766`. It reports local identity, peers, bilateral agreements, memberships, authority grants/expiry, inbound sync freshness, conflicts, and governance events. It has no enrollment or mutation route.
- **Tests configured:** Oracle store/authority tests, read API tests with persisted grants, SRR read/write authority tests, federation origin-signature and schema tests, challenge TTL/admission tests, two-node exchange/replay/conflict/revocation tests, and dashboard loopback/read-only tests. Workflow validates the federation, authority, and governance schemas and compiles Python sources.
- **CI result:** Current-head Actions runs `48813598140` (push) and `48813605286` (pull_request) both failed before any job steps were allocated. Job step lists are null/empty, runner ID is 0, and job-log download for job `150083211648` returns 404 BlobNotFound. This is a GitHub Actions runner/platform allocation failure; it does not establish a source-test failure and is not a passing test run. The expanded test suite remains unverified.
- **Review / merge gate:** PR #10 remains draft and unmerged. No independent review submission is recorded. Although GitHub reports the branch mergeable, do not merge until current-head CI executes and passes and independent review is recorded.
- **Branch consolidation:** PR #3 was closed as superseded after its authority schemas, grant logic, governance event contract, origin-signature work, and dashboard concept were ported into PR #10. PR #4 Registry Steward was closed as deferred; its branch is retained for a later rebase onto the canonical store. PR #23 in RP13E was not touched.
- **Not yet implemented:** Live RP13E/CHIRP carrier adapter (blocked on the separate RP13E carrier contract); federation HTTP service launcher and production key custody; signed global revocation/tombstone exchange; durable cursor pagination beyond the bounded 100-record batch; continuous sync scheduler; request-level rate limiting; independent network interoperability; conflict adjudication; backup/restore drills; consensus; production TLS/deployment. No live peer synchronization or production readiness is claimed.

## 2026-12-11 — Final Oracle 0.4 implementation pass

- **Branch head before this ledger update:** 9defec9f142dcc814667b70e7f539010031ff8fa on feat/oracle-0.4-federation-mainline.
- **Authority/runtime integration:** Added persisted exact assertion.read gates to SRR and Oracle API reads; SRR writes bind the reporter grant into the assertion envelope and use the local node signer. Historical grant verification checks principal, action, namespace, validity interval, and revocation time.
- **Lifecycle integrity:** A terminal assertion lifecycle event cannot be exported from the low-level store unless a matching schema-validated governance receipt exists and its retained grant was valid at the event time. Receivers apply only revoked when their own namespace scope and federation.lifecycle.revoke grant both allow it; otherwise the imported assertion remains a claim in recorded state. Other terminal lifecycle kinds are not yet federated.
- **Durable history:** Authority grant scope/issuer/validity is immutable; grant deletion and reactivation are blocked. Local peer identity pins, remote peer key/scope pins, bilateral agreement identity/scope, membership identity, federation records, inbox receipts, import receipts, conflicts, and governance events have append-only or irreversible lifecycle guards.
- **Handshake controls:** 60-second challenge/ack/bundle lifetime; 1,024 global pending challenge cap; 8 inbound pending challenges per peer; 4 outbound pending challenges per peer.
- **Status index:** dashboard/index.html is both a static project-status page (via dashboard/project-status.json) and a local runtime view when served by the loopback-only status service. The static page is ready for a static host; no Pages deployment was configured.
- **Current CI retry:** Run 48815258915 attempt 2 on head 9defec9f142dcc814667b70e7f539010031ff8fa again failed before any job steps were allocated. Jobs 150089910063 and 150089910681 have no steps/log URLs; downloading job 150089910063 returns 404 BlobNotFound. This is not a code-test result; no tests ran.
- **Review / merge:** PR #10 remains draft, GitHub-mergeable but unverified, with no independent review submission. No merge or deployment. PR #3 is superseded and closed; PR #4 is deferred and closed; PR #23 remains untouched.
- **Production status:** This is a software foundation prototype with transport-neutral HTTP exchange and two-node tests configured. It is not a live federation service or production-ready deployment.


## 2026-12-11 — Final current-head Actions retry

- **Tested commit:** `610708372cc34a5b800ba63183d9a2665ba28c9b`.
- **Actions run:** `48815602748`, retry attempt 2, failed before steps were allocated. Jobs `150090579840` and `150090580126` have no steps and no log URLs; fetching job `150090580126` returns 404 BlobNotFound.
- **Conclusion:** No Python or governance-file tests executed. This remains an Actions runner/platform allocation failure, not a source-test result. PR #10 remains draft, unmerged, and requires an actual passing run plus independent review.


## 2026-12-11 — Hosted-runner allocation discriminator

- **Probe added:** The Oracle workflow now includes a separate minimal `ubuntu-latest` job named `hosted-runner-allocation-probe` with no checkout, secrets, dependencies, or repository code; its only step prints `runner-assigned`.
- **Run:** `48815999369` on head `d24821c48747402d7ee3e6958f88a72d1fa4fd24`.
- **Result:** All three jobs (`hosted-runner-allocation-probe`, `python-prototypes`, and `governance-files`) failed before any steps were allocated. Every job has `steps: null` and `logs_url: null`; the probe job log request returns 404 BlobNotFound.
- **Interpretation:** This rules out the Oracle Python commands as the immediate cause of these failed runs. The minimal standard hosted-runner probe cannot start either. The remaining discriminator is the run-page startup annotation, which is not exposed by the connected job/log interface. Check that annotation for billing/spending-limit, repository Actions policy, or workflow authorization wording before changing source code.
- **Status:** No tests ran. Do not merge PR #10 until the runner issue is resolved, the full test workflow executes successfully, and independent review is recorded.


## 2026-12-13 — Oracle 0.4 canonical SQLite schema

- **Record / project:** Venice Oracle — PR #10 federation foundation.
- **Change type:** Implemented on `feat/oracle-0.4-federation-mainline`; review and hosted CI remain blocked.
- **Commit range:** SQL schema and store updates begin at `6b95203270e3efd76dce1fed03b1b1d7df102b84`; branch reconciliation commit `4798737fdae8ccf315ac07bcf1fbc8bdec8c0288`.
- **Files:** `prototypes/oracle_store/schema.sql`, `store.py`, `authority.py`, `test_oracle_store.py`, `README.md`, `.github/workflows/oracle-checks.yml`.
- **Implemented:** Centralized assertion, lifecycle, authority-grant and governance-event DDL; version 1 recorded through SQLite `PRAGMA user_version`; transactional schema application; additive version-0 initialization; fail-closed rejection of future schema versions; authority DDL removed from runtime module initialization; tests added for version, reopen/idempotence and unsupported future versions.
- **Validation performed:** Independently executed the checked-in schema DDL against SQLite in an isolated in-memory database; all four domain tables and version 1 were created. This is a schema smoke check, not the full Python test suite.
- **CI status:** Latest workflow runs `49065436988` and `49065431378` failed before runner assignment; all jobs had no steps or logs. Full test suite remains unexecuted by GitHub Actions.
- **Branch integration:** Main's handoff v0.1.2 commit was reconciled into the feature branch; compare now reports 182 commits ahead and 0 behind.
- **Review / merge:** No independent review submission is recorded. PR #10 remains draft and unmerged. No merge or deployment is claimed.
