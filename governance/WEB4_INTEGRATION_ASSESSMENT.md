# Web4 Integration Assessment for Venice Oracle

**Document ID:** ORACLE-WEB4-INTEGRATION-ASSESSMENT  
**Version:** 0.1.0  
**Status:** PROPOSED — NOT RATIFIED; assessment only  
**Owner:** Venice Oracle governance  
**Scope:** LCT, T3/V3, MRH, R6/R7, `web4-policy`, witnessing, smart-node mesh  
**Decision:** Selective integration candidate; no production dependency or conformance claim.

## 1. Executive decision

Web4 is a coherent research-stage substrate for machine identity continuity, contextual evidence, bounded relevance, policy evaluation, and witnessed action records. These ideas align with Venice's need for accountable autonomous nodes and bounded self-repair.

Venice should reuse or adapt individual Web4 primitives behind explicit adapters. Web4 is not a replacement for RP-13/RP-13E, L-Web resource handles, SRR authoritative assertion records, BeachBoard events, or Venice's namespace governance.

**Architecture decision:** preserve two planes.

- **Fast machine plane:** RP-13 / RP-13E, L-Web, SRR local indexes, BeachBoard, lightweight discovery and local operation.
- **Governance / identity / repair plane:** Venice Oracle contracts plus selectively adopted LCT-style identity continuity, R6 action context, T3/V3 evidence dimensions, MRH-style bounded context, policy evaluation, and witnessing.

Nodes that do not require Oracle-mediated authority must continue operating with lightweight local mechanisms. Oracle availability must not become a universal runtime dependency.

## 2. Component disposition

| Web4 component | Venice disposition | Boundary / required proof |
|---|---|---|
| LCT | **Adapt / prototype** | Model persistent principal presence and witnessed key/device lineage. Do not assume LCT is interchangeable with a key, certificate, DID, or Oracle authority record. |
| R6 | **Adapt** | Map Oracle request context into Rules/Role/Request/Reference/Resource inputs and preserve the resulting decision evidence. R6 is not RP-13E. |
| R7 | **Defer** | Evaluate reputation back-propagation only after R6 mapping, evidence quality, and manipulation risks are tested. |
| T3/V3 | **Adapt cautiously** | Initially store explicit evidence dimensions and provenance. No scalar trust score, automatic privilege, or universal trust ranking. |
| MRH | **Use as a design reference** | Apply bounded context, hop limits, budgets, and typed traversal to SRR queries. MRH does not replace SRR or prove deterministic reverse-index rebuilds. |
| RDF vocabulary | **Map selectively** | Preserve exact external IRIs, source/version, semantic rationale, and mapping status. Similar labels do not imply equivalent semantics. Unknown terms remain opaque. |
| web4-policy | **Prototype behind Oracle adapter** | Treat evaluator output as an input, not final authority. Require explicit policy coverage for consequential operations; handle default-Allow safely. |
| Witnessing / append-only evidence | **Adopt pattern** | Retain signed/witnessed decision and operation receipts with provenance, correction links, and privacy controls. |
| ATP/ADP economy and Hub society model | **Defer** | Out of scope unless Venice separately adopts an economic/social model. |

## 3. Venice authority model

Venice Oracle remains authoritative for Venice namespace governance and the governance records it owns. Namespace authorities retain delegated authority within their registered scope. Oracle coordinates cross-namespace policy references, escalation, and conflict handling; it must not silently centralize every local decision.

Keep these concepts distinct:

1. **Identity continuity:** which principal/key lineage is being represented (LCT-style evidence may help).
2. **Role and delegation:** what role a principal has, in which namespace, and who delegated it.
3. **Evidence:** what tests, observations, witnesses, and history support a claim (T3/V3 may organize evidence).
4. **Policy decision:** whether the exact operation is permitted under an identified policy and authority.
5. **Execution capability:** the narrow, expiring authority a node may enforce.
6. **Resource budget:** limits on work, bytes, time, depth, and consumption.

An LCT or T3/V3 record does not itself grant permission. A Machine HR result is evidence, not a role assignment. A role label supplied by the requester is not proof of authority. The adapter must obtain the effective role from trusted, policy-bound context.

A valid locally verifiable capability may be used offline within scope and expiry. Revocation freshness and policy-version requirements remain explicit. Oracle outage must not block low-risk local network operations.

## 4. Policy-engine integration and default-Allow hazard

The reviewed Web4 `web4-policy` implementation includes a no-matching-norm path that returns `Allow` (including a test named `no_norms_default_allow`). This can be useful in an open cooperative environment, but it is unsafe to treat as sufficient authorization for consequential Venice operations.

The Oracle adapter therefore MUST:

- distinguish an evaluator's decision from proof that an applicable policy rule was evaluated;
- preserve the matched norm/rule identifier and escalation metadata;
- require explicit policy coverage for consequential operations;
- convert an uncovered consequential `Allow` into `defer` / indeterminate, never into an execution capability;
- permit low-impact open operations only through a separately configured, explicit allowlist;
- preserve explicit Deny;
- map Warn/Escalate to a non-granting conditional/deferred outcome until conditions or supervisory review are satisfied;
- never mint a production capability or claim cryptographic verification.

This is a Venice adapter policy, not a claim that Web4 itself has changed.

## 5. SRR, MRH, and L-Web boundaries

SRR remains Venice's relationship-memory and assertion-provenance layer. Authoritative assertion records remain the source of truth; reverse indexes are derived, deterministic, and rebuildable.

MRH-style context can inform bounded traversal plans:
- namespace/graph scope;
- start resource and allowed predicates/directions;
- maximum depth and result count;
- work, memory, byte, bandwidth, and time budgets;
- cancellation and explicit partial/truncated results.

Do not expose unrestricted SPARQL to untrusted peers in the first implementation. Do not assume MRH supplies Venice's generation-aware resource semantics. L-Web references retain namespace/table/generation/handle checks; stale generations fail explicitly.

## 6. Smart-node tiering

| Tier | Expected role | Web4 footprint |
|---|---|---|
| Tier 0 constrained radio/sensor | Transport, local sensing, bounded forwarding | No full RDF store, tensor engine, or LCT policy runtime required |
| Tier 1 ordinary edge node | Local discovery, bounded SRR cache, queued evidence | Lightweight identity reference and local policy/capability checks where needed |
| Tier 2 Bridge / capable peer | Local indexing, bounded graph queries, witness collection, delegated repair | Optional LCT verification, adapter, evidence aggregation |
| Tier 3 Oracle / supervisor | Cross-namespace governance, policy evaluation, conflict resolution, audit | Full governance adapter and selected Web4 libraries may be evaluated |

The tier is a deployment profile, not a trust ranking. A higher-capability node does not automatically receive more authority.

## 7. Self-repair workflow

1. Detect and classify a fault.
2. Capture source, version, hashes, timestamps, and relevant logs.
3. Determine whether the target is a derived index or authoritative state.
4. For a derived index, run a pre-authorized deterministic rebuild within budget.
5. For authoritative changes or shared infrastructure, create an R6-style request and obtain a scoped Oracle/namespace decision.
6. Execute only within the granted scope, audience, expiry, and budget.
7. Run integrity and regression checks.
8. Record an operation receipt with actor, authority, policy, evidence, before/after references, resource use, and result.
9. Escalate on ambiguity or failed verification; never invent missing authoritative assertions.

## 8. Prototype and acceptance plan

The companion prototype in `prototypes/web4_adapter/` maps an Oracle Governance Decision Record into an R6-shaped request and normalizes an evaluator response. It is deliberately dependency-free and does not import Web4 crates.

Acceptance requirements:
- Required Oracle request fields are validated.
- Effective role comes from trusted adapter context, not requester-supplied type/label.
- R6 mapping preserves requester, operation, purpose, request ID, resource scope, audience, and policy reference.
- Explicit Deny remains Deny.
- Warn/Escalate do not produce a permit.
- An uncovered consequential Allow is deferred.
- An uncovered low-risk Allow is accepted only when its operation class is explicitly allowlisted.
- A matched applicable norm may produce a permit only when evaluator result is Allow and trusted role context is present.
- No code path mints a production capability, verifies signatures, or claims cryptographic trust.
- Tests run offline with the Python standard library.

The prototype is a mapping/decision-boundary test harness, not a complete R6 implementation or production authorization service.

## 9. Version, licensing, and maturity controls

Canonical upstream candidate: [dp-web4/web4](https://github.com/dp-web4/web4).

Before adding any dependency:
- pin an exact commit and package version;
- inspect the current package source, API stability, tests, and conformance fixtures;
- verify which crates/packages are actually published;
- review AGPL-3.0-or-later licensing, subdirectory notices, patent terms, and distribution/combination implications with qualified counsel;
- perform dependency and supply-chain review;
- test offline operation, key rotation, issuer/key revocation, stale evidence, delegation, and namespace conflicts.

The previously reviewed upstream status described a research/prototype maturity level and an A1 assurance ceiling, not production certification. Recheck current upstream status before any adoption decision. Do not represent the project as independently security-certified.

## 10. Explicit non-goals

This assessment does not:
- adopt Web4 as a production dependency;
- ratify the Oracle governance contracts;
- change RP-13's 13-byte frame or RP-13E's experimental 19-byte envelope;
- replace L-Web handles, SRR, or BeachBoard;
- create a global trust score;
- grant roles or production permissions based on T3/V3;
- require every node to contact Oracle;
- authorize deployment or changes to live infrastructure.

## 11. Decision gates

1. **Prototype gate:** adapter mapping and unit tests pass.
2. **Semantic gate:** exact Web4 source/version and R6 field semantics are pinned and independently reviewed.
3. **Security gate:** default-Allow, role provenance, delegation, revocation, offline freshness, and policy-conflict tests pass.
4. **Interoperability gate:** shared fixtures pass against a pinned Web4 implementation.
5. **License gate:** code reuse and distribution model reviewed.
6. **Ratification gate:** Venice owner and relevant namespace authorities approve a versioned adoption decision.

Until all required gates pass, status remains **selective integration candidate / prototype only**.
