# Venice Oracle — System of Record

**Version:** 0.1.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## 1. Purpose
Defines how canonical Oracle records are represented, sourced, updated, and audited. It does not replace the source-of-truth rules of individual project repositories or protocol specifications. Oracle 0.1 uses version-controlled files; no database or API is assumed.

## 2. Authority hierarchy
1. Explicit owner-approved governance decision for the question at hand.
2. Current authoritative project repository state for that project's implementation.
3. Designated authoritative protocol repository and version for protocol semantics.
4. Oracle's approved registry and decision records for cross-project governance.
5. Generated exports, caches, dashboards, and summaries.
6. Unverified reports or recollections.

This hierarchy does not authorize deleting lower-ranked evidence. Preserve conflicts and document the decision that resolves them.

## 3. Record envelope
| Field | Meaning |
|---|---|
| id | Stable unique identifier |
| type | project, protocol, agent, resource, decision, audit, etc. |
| title | Human-readable name |
| status | Lifecycle state |
| source | Repository, URL, document, role, or system |
| observed_at | When information was observed |
| verified_at | Last independent check; null if not verified |
| confidence | Explicit confidence label and rationale |
| owner | Responsible project/person/role |
| tags | Search/classification terms |
| data | Type-specific fields |
| updated_at | Last record update |

Lifecycle states: reported (not independently checked); observed (directly seen but not fully validated); verified (checked by stated method); proposed (awaiting decision); stale (may no longer be current); retired (inactive, history retained); rejected (explicitly declined).

Do not label a claim verified merely because it appears in a README, generated response, or unreviewed PR.

## 4. Updates from AI clients
These rules govern canonical Oracle records, not ordinary software development. AI clients may implement software changes on authorized feature branches, including code that reads, validates, exports, or updates Oracle records.

For canonical record changes:
1. Read the current canonical record.
2. Prepare a patch containing changed fields and reasons.
3. Include source, observation timestamp, confidence, and verification method.
4. Submit the patch for required owner approval.
5. Apply the approved change with revision/conflict checking.
6. Append a changelog/audit event and regenerate dependent exports if any exist.

AI clients must not silently overwrite canonical records or resolve conflicting observations by choosing one without an authorized decision. Code implementation and canonical record approval are separate workflows. Human approval for canonical data must not be interpreted as a prohibition on implementing code.

## 5. Provenance
For material assertions record the source and exact location, observation time, whether directly inspected, verification method/result, and limitations or conflicts. Prefer concise records and links over copying source documents.

## 6. Change history
Consequential changes should record record ID, prior/new revision, summary, proposer, approver if required, timestamp, evidence links, and validation performed. Git history does not replace a clear explanation of governance decisions.

## 7. Future API/database compatibility
Any future implementation must preserve stable IDs, provenance, lifecycle states, revision/conflict detection, authorization scopes, audit history, exportability, and offline/read-cache behavior. Proposed endpoints are not implemented merely because they are documented.
