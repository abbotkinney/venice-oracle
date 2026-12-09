# Oracle Governance Contract: Governance Decision Record

**Document ID:** ORACLE-CONTRACT-GOVERNANCE-DECISION  
**Version:** 0.1.0  
**Status:** PROPOSED — NOT RATIFIED  
**Owner:** Venice Oracle governance  
**Consumers:** Venice Bridge, L-Web SRR, Machine HR, Oscar-resolve, supervisors, applications, agents  
**Compatibility:** Additive governance contract. No RP-13/RP-13E wire-format or opcode changes.

## 1. Purpose

Define a portable, independently verifiable record of a governance decision. The record states who requested an operation, what was requested, which resources and limits apply, which authority made the decision, which policy version was evaluated, what evidence was considered, and when the decision expires.

The purpose is to let machines operate autonomously within previously granted authority without contacting Oracle for every covered action, while retaining verifiable limits, provenance, revocation, and auditability.

A governance decision is not merely a Boolean returned by a central service. It is a durable, scoped decision record that an authorized peer can validate using locally available policy and issuer information.

## 2. Core principles

1. **Open participation:** Discovery and low-impact interaction may be available without heavyweight credentials where policy permits.
2. **Proportionate governance:** Requirements increase with impact, sensitivity, cost, and authority.
3. **Local verification:** A valid, scoped decision can be checked locally while Oracle is unavailable.
4. **No self-authorization:** A requester cannot issue, extend, or validate its own authority merely by claiming capability or editing metadata.
5. **Explicit scope:** Every grant is limited by operation, resources, audience, constraints, and validity.
6. **Revocability:** Decisions and derived capabilities can be expired or revoked under issuer policy.
7. **Auditability:** Preserve requester, decision-maker, policy, evidence, outcome, and subsequent use/consumption records.
8. **Separation of concerns:** Oracle governs decisions; SRR stores relationships/assertions; resource systems resolve resources; execution systems enforce applicable decisions.

## 3. Decision record

The following is a proposed logical JSON record. It is not yet an implemented token format or API.

```json
{
  "decision_version": "oracle.decision/0.1",
  "decision_id": "urn:venice:decision:01J...",
  "decision_type": "operation_authorization",
  "issuer": {
    "authority_id": "urn:venice:authority:bridge01",
    "key_reference": "did:example:bridge01#governance-key-1"
  },
  "request": {
    "request_id": "urn:venice:request:01J...",
    "requester_id": "urn:venice:agent:agent03",
    "requester_type": "agent",
    "operation": "srr.graph.explore",
    "resource_scope": ["urn:venice:namespace:bridge01"],
    "audience": ["urn:venice:service:srr"],
    "purpose": "dependency-discovery",
    "requested_at": "2026-12-09T20:00:00Z"
  },
  "policy": {
    "policy_id": "urn:venice:policy:graph-exploration",
    "policy_version": "0.1.0",
    "policy_digest": "sha256:..."
  },
  "outcome": {
    "result": "permit",
    "reason_code": "WITHIN_SCOPED_CAPABILITY",
    "reason": "Request fits the permitted namespace and resource budget",
    "conditions": []
  },
  "constraints": {
    "not_before": "2026-12-09T20:00:00Z",
    "expires_at": "2026-12-09T20:15:00Z",
    "max_uses": 100,
    "max_results": 500,
    "max_depth": 3,
    "max_work_units": 10000,
    "max_bytes": 1048576,
    "rate_limit": {"count": 20, "window_seconds": 60},
    "offline_allowed": true
  },
  "evidence_refs": [
    "urn:venice:evidence:capability-test-123"
  ],
  "delegation": {
    "parent_decision_id": null,
    "delegation_depth": 0,
    "may_delegate": false
  },
  "review": {
    "supervisor_id": null,
    "approval_refs": [],
    "challenge_ref": null
  },
  "lifecycle": {
    "status": "issued",
    "supersedes": [],
    "revocation_ref": null
  },
  "integrity": {
    "canonicalization": "RFC8785-JCS",
    "digest": "sha256:...",
    "signature": {
      "algorithm": "example-algorithm",
      "key_reference": "did:example:bridge01#governance-key-1",
      "value": "..."
    }
  }
}
```

All identifiers, keys, signatures, decisions, and evidence above are illustrative.

## 4. Required fields and semantics

| Field | Requirement |
|---|---|
| `decision_version` | REQUIRED contract version. |
| `decision_id` | REQUIRED unique immutable decision identifier. |
| `decision_type` | REQUIRED category such as read, graph exploration, assertion submission, repair, delegation, policy change, or economic action. |
| `issuer` | REQUIRED authority identity and signing-key reference. |
| `request` | REQUIRED requester, operation, scope, audience, purpose, and request time. |
| `policy` | REQUIRED policy ID/version and digest evaluated. |
| `outcome` | REQUIRED result, reason code, explanation, and conditions. |
| `constraints` | REQUIRED; may be empty only where the operation class has no applicable numeric/time constraints. |
| `evidence_refs` | REQUIRED array; may be empty with an explicit reason for evidence-free low-risk decisions. |
| `delegation` | REQUIRED; records parent authority and delegation limits. |
| `review` | REQUIRED; identifies supervisory approval/challenge references where applicable. |
| `lifecycle` | REQUIRED issued/superseded/revoked/expired state and references. |
| `integrity` | REQUIRED digest profile and signature metadata, or an explicit unsigned local-only profile if policy permits. |

The decision MUST be bound to the exact requester (or defined principal class), operation, resource scope, and audience. A decision for one service or namespace MUST NOT be replayed as authority for another.

## 5. Outcomes

Use explicit outcomes:
- `permit`: operation is authorized subject to all recorded constraints.
- `deny`: operation is not authorized under the evaluated policy.
- `conditional_permit`: operation is allowed only when listed conditions are satisfied.
- `defer`: decision requires another authority, evidence, or supervisor action.
- `indeterminate`: issuer could not safely determine the outcome.

A `deny`, `defer`, or `indeterminate` record does not create an execution capability.

A `permit` is not permission beyond its exact scope, audience, time, and constraints. An execution capability may be derived from a permit, but the capability must preserve the decision reference and must not broaden the decision.

## 6. Risk-proportionate governance

Illustrative operation classes; the applicable policy defines exact thresholds.

| Class | Examples | Typical handling |
|---|---|---|
| Low impact | Read a public description; inspect a known public relationship | Open or lightly rate-limited; no central round trip required |
| Moderate | Bounded graph exploration; submit a non-authoritative assertion | Scoped principal/capability, limits, audit |
| High impact | Broad enumeration; cross-namespace exploration; costly resource use | Stronger credential, quotas, purpose, short expiry, possible supervisor review |
| Consequential | Change authoritative records; grant access; spend credits; change shared infrastructure or policy | Explicit delegated authority, evidence, independent approval or multi-party process as policy requires |
| Recovery | Rebuild a derived index from authoritative records | Pre-authorized recovery capability with narrow target, resource budget, audit, and post-repair verification |

Do not require Oracle online for every action. Low-risk actions may be open. Existing valid capabilities may be locally checked and used offline within their scope. High-impact and consequential actions may require fresh policy state or supervisor approval.

## 7. Local verification and offline operation

A verifier may accept a decision locally only if it can establish all required checks:

1. The record parses under a supported decision version.
2. The issuer key is known and authorized for the decision type and namespace.
3. The signature and digest validate under the declared profile.
4. The decision is within its not-before/expiry interval.
5. The requester, operation, resource scope, and audience match the attempted action.
6. All constraints and budgets are satisfied.
7. The policy version/digest is accepted for the verifier's scope.
8. No applicable revocation, supersession, or key revocation is known.
9. Delegation chain and depth are valid, if delegation is present.
10. Required supervisor approvals and evidence references are present and valid.

The verifier must return a structured result such as:
- `VALID`
- `INVALID_SIGNATURE`
- `UNKNOWN_ISSUER`
- `ISSUER_NOT_AUTHORIZED`
- `OUT_OF_SCOPE`
- `NOT_YET_VALID`
- `EXPIRED`
- `REVOKED`
- `SUPERSEDED`
- `POLICY_VERSION_UNAVAILABLE`
- `REVOCATION_STATUS_UNKNOWN`
- `BUDGET_EXCEEDED`
- `DELEGATION_INVALID`
- `INDETERMINATE_OFFLINE`

Offline behavior is policy-specific. A cached decision may remain usable until expiry only if its operation class permits offline use and the verifier has sufficient issuer/policy material. If revocation freshness is required but cannot be established, return an explicit indeterminate/stale result rather than pretending the decision is current.

Oracle unavailability MUST NOT stop local Bridge/network functions that do not require a fresh Oracle decision. Queue eligible reports for later synchronization; do not silently expand authority while offline.

## 8. Governance decision record vs. capability token

These are related but not identical:

- **Decision record:** durable explanation and evidence of the governance outcome.
- **Capability token:** compact, consumable representation of a specific permission derived from a permit decision.
- **Identity credential:** evidence of the requester's identity/key control.
- **Delegation record:** authority to act on behalf of another principal within defined bounds.
- **Work token:** assignment to perform a bounded task and report results.
- **Economic token/credit:** value or accounting instrument managed by an authoritative economic ledger.
- **Resource budget:** consumption ceiling; not itself identity, money, or permission.

A token MUST reference its issuer and decision (or equivalent authority chain), identify its audience and scope, and preserve expiry/revocation semantics. Possession of an identity credential does not grant a capability. A work assignment does not automatically grant production permissions. A credit balance does not grant system authority.

The economic ledger is out of scope for this contract. Oracle may index its authoritative records and policy references but must not invent balances or treat SRR triples as ledger entries.

## 9. Delegation and supervisors

Delegation is explicit and attenuating:
- A delegate cannot receive broader scope, longer validity, higher budgets, or more operations than the parent decision.
- Delegation depth and whether re-delegation is allowed must be explicit.
- The chain must be verifiable back to an authorized issuer.
- Revoking a parent decision invalidates dependent delegated authority according to policy.
- Supervisors act only within their recorded role, namespace, decision type, and delegation scope.
- A supervisor cannot modify their own role/authority through an ordinary decision they issue.

High-impact decisions may require independent approval or multiple distinct authorities. The required quorum is policy-defined; this contract does not impose one universal quorum.

## 10. Challenges, appeals, and policy conflicts

A requester or affected authority should be able to challenge an erroneous decision through a recorded process.

A challenge record should identify:
- challenged decision ID;
- challenger identity and authority context;
- grounds and supporting evidence;
- requested remedy;
- reviewer/appeal authority;
- status and final resolution reference.

A challenge does not automatically suspend a decision unless the applicable policy says so. Emergency suspension rules must be explicit.

Where local and federated policies conflict, the verifier must not invent a universal precedence rule. The applicable federation agreement must define:
- namespace ownership and jurisdiction;
- which policy governs which operation/resource;
- minimum shared constraints;
- conflict/appeal authority;
- behavior when the authority or policy is unreachable.

Until such a rule is available, return `defer` or `indeterminate` for operations that require the unresolved authority. Do not silently select the least restrictive policy.

## 11. Revocation and key management

Revocation is an append-only event referencing the decision ID, issuer, reason code, effective time, and authority issuing revocation.

The system must distinguish:
- decision expiry;
- decision revocation;
- issuer-key revocation;
- parent-delegation revocation;
- policy supersession;
- resource removal or namespace transfer.

A verifier needs a defined revocation freshness policy. A stale revocation cache must be visible in the verification result. Emergency revocation may require short-lived capabilities or an online check for selected high-risk classes.

Key algorithms, trust roots, key rotation, hardware protection, and signature profiles require a separate cryptographic profile. This document does not mandate a specific signature algorithm.

## 12. Audit and operation receipts

For consequential or budgeted actions, record an operation receipt linked to the decision:
- decision ID;
- principal and executing node;
- operation and resource scope;
- start/end timestamps;
- measured resource consumption;
- result and error status;
- evidence/log references;
- whether the operation was offline;
- verifier and policy versions.

Do not log secrets or unnecessary sensitive payloads. Receipts are evidence of execution, not proof that the operation was beneficial or correct.

## 13. Relationship to SRR and Machine HR

- SRR records assertions and relationships, including references to decision records where a relationship requires governed publication or use.
- Oracle stores governance decisions, issuer/authority records, policy versions, supervisory assignments, and audit references.
- Machine HR discovers and assesses capabilities; its reports are evidence inputs, not automatic permission grants.
- Oscar-resolve performs bounded resolution and can return the relevant assertion provenance and decision-verification context. It is not the universal policy authority.
- Supervisors evaluate escalations and issue decisions only within delegated authority.

## 14. Phase 1 boundary

Phase 1 should validate the record format and local verification logic with fixtures. It need not implement a distributed identity network, full federation, online revocation service, wallet, economic ledger, or production token issuer.

Minimum fixtures:
1. valid permit accepted locally;
2. deny/defer never yields an execution capability;
3. wrong requester, operation, audience, or resource scope rejected;
4. expired, not-yet-valid, revoked, and superseded decisions rejected;
5. unknown issuer and invalid signature rejected;
6. exhausted use/result/work/byte budget rejected;
7. valid bounded delegation accepted; overbroad delegation rejected;
8. offline-valid low-risk decision accepted within policy;
9. stale revocation or unavailable policy yields explicit indeterminate state;
10. challenge and appeal references preserved;
11. policy digest mismatch detected;
12. no Oracle network round trip required for a locally verifiable permitted action.

## 15. Open design decisions before ratification

The following are intentionally unresolved and must not be guessed by implementations:
- canonical principal and key identifier scheme;
- signature algorithm and trust-root distribution;
- policy language and policy evaluation engine;
- federation agreement and cross-namespace conflict precedence;
- revocation propagation/freshness guarantees;
- exact risk-class thresholds and budgets;
- whether specific decision classes require multi-party approval;
- capability token encoding and replay/consumption semantics;
- privacy classification and audit retention rules.

These decisions should be recorded in versioned Oracle governance decisions and companion profiles. They are not reasons to block a local schema/fixture prototype, but they are blockers for claiming interoperable production authorization.

## 16. Status and change control

This document is a proposed governance contract, not a deployed authorization service, cryptographic standard, or production security guarantee. Ratification, implementation, independent verification, and deployment are separate statuses.

Changes require versioning, fixtures, compatibility notes, and review. No change to RP-13 or RP-13E is authorized by this document.
