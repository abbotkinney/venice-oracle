# Main Oracle workspace — wireframe v0.1

**Status:** PROPOSED — design groundwork only  
**Target:** desktop-first responsive operator workspace; useful on a phone in read-only/compact mode.

```text
┌──────────────────────────────────────────────────────────────────────┐
│ VENICE ORACLE     Local / Federated     Evidence freshness     [Me]  │
├──────────────┬───────────────────────────────────────────────────────┤
│ OVERVIEW     │ SYSTEM HEALTH                                         │
│ Projects     │ Oracle: local / offline / degraded / reachable         │
│ Resources    │ Federation peers: known / reachable / stale / unknown  │
│ Agents       │ Policy bundle: version + digest + activation status   │
│ Assertions   ├───────────────────────────────────────────────────────┤
│ Relationships│ DECISIONS NEEDING ATTENTION                            │
│ Governance   │ conflicts | expired evidence | escalations | failures  │
│ Audit        ├───────────────────────────────────────────────────────┤
│ Proposals    │ PROJECT & RESOURCE MAP                                 │
│ Settings     │ projects → namespaces → services → agents/resources    │
│              ├───────────────────────────────────────────────────────┤
│              │ EVIDENCE / ACTIVITY                                    │
│              │ timeline: claim → source → test → decision → outcome  │
└──────────────┴───────────────────────────────────────────────────────┘

Selected record drawer:
  identity / issuer / authority / scope
  claim and typed relationships
  source links, observed_at, expires_at, version, digest
  confidence basis + independent corroboration + disagreement
  policy evaluated + evaluator version + matched rule
  outcome + reason + conditions + review / correction history

Action preview:
  exact operation | target | audience | data class
  permissions | resource/time/work budgets | expiry
  reversible? | rollback plan | offline behavior
  policy version | evidence refs | required approver
  [Cancel] [Request approval] [Execute if already authorized]
```

## Primary screens

### 1. Overview
- Local node status and federated peer status are separate.
- Display service health and evidence freshness separately.
- No network reachability must not imply data loss or authority loss.
- Surface queues, conflicts, policy activations, and unresolved escalations.

### 2. Project / namespace registry
- Canonical repository and specification links.
- Authority owner, current version, branch/commit, observed date.
- Status vocabulary: proposed, reported, observed, implemented, tested, independently reviewed, verified, merged, deployed, retired.
- Never infer deployment from a merged commit.

### 3. Agent and resource “interview”
- Candidate declaration → identity/interface checks → safe synthetic tests → capability evidence → limits → task match.
- Show each capability as declared / demonstrated / independently verified / limited / unavailable / unknown / revoked.
- Discovery never grants credentials or write permissions.

### 4. Assertions and relationships
- Typed subject–predicate–object edges, exact vocabulary IRI, namespace, source, validity interval.
- Incoming and outgoing traversal with bounded depth, result count, work and byte budgets.
- Show derived indexes as rebuildable projections; preserve authoritative assertion records.

### 5. Governance decisions
- Request, role evidence, authority chain, policy ID/version/digest, matched rule, decision, constraints, expiry, revocation and audit receipt.
- Deny remains deny; warning/escalation never silently becomes permit.
- Unmatched consequential allow becomes defer/indeterminate.

### 6. Federation
- Peer identity, trust basis, shared namespaces, accepted schemas, policy compatibility, freshness, and revocation status.
- Each society retains local sovereignty; federation is negotiated and scoped.
- Explicit join, suspend, leave, and data-retention states.

## Accessibility and failure states
- Keyboard-first navigation, semantic labels, high contrast, scalable type, reduced motion.
- Never rely on color alone for trust or severity.
- Offline, stale, partial, conflict, unverified, revoked, and failed states each have text labels.
- Every chart or graph has a text/table equivalent.
