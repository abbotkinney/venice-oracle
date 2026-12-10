# Governance Event Record Contract

**Version:** 0.1  
**Status:** PROPOSED — requires owner ratification  
**Schema:** `schemas/governance-event.schema.json`

## Purpose

A governance event records an observed lifecycle fact about a consequential action. It is distinct from a decision record:

- A **decision** records what an authorized decision-maker allowed, denied, deferred, or conditioned, and why.
- An **event** records what a platform or trusted observer says actually happened.
- An **execution receipt** records what an executor attempted and the result it observed.
- An **operational log** records diagnostic runtime behavior and is not, by itself, governance evidence.

A decision does not prove execution. A platform event does not prove that the action was properly authorized. Keep the records linked by stable identifiers.

## Required event envelope

Every consequential event must contain:

| Field | Meaning |
|---|---|
| `event_id` | Globally unique event identifier |
| `event_type` | Typed lifecycle fact, such as `change.merged` |
| `occurred_at` | Event time from the source, when available |
| `recorded_at` | Time Oracle recorded the observation |
| `subject` | Exact resource/action affected |
| `actor` | Platform principal or observer identity; distinguish account from human operator |
| `authority` | Authority basis, scope, issuer, and evidence reference; never infer from actor name |
| `decision_ref` | Applicable decision receipt, or explicit null with reason |
| `source` | System that emitted or supplied the evidence |
| `evidence` | Immutable identifiers/URLs/digests for source evidence |
| `outcome` | Observed state and verification status |
| `review` | Independent-review status and evidence |
| `deployment` | Deployment status, separately from merge status |
| `correlation` | Related command, request, event, and causation identifiers |
| `schema_version` | Version of this record contract |

## Event lifecycle vocabulary

Use precise event names rather than a single mutable status field. Initial vocabulary:

- `change.proposed`
- `change.authorized`
- `change.rejected`
- `change.committed`
- `change.reviewed`
- `change.merged`
- `change.deployed`
- `change.verified`
- `change.rolled_back`
- `capability.tested`
- `authority.granted`
- `authority.revoked`
- `resource.discovered`
- `execution.started`
- `execution.completed`
- `execution.failed`
- `execution.deferred`

Events are facts, not commands. A `change.authorized` event must not trigger a merge unless a separate executor has a valid capability and policy decision.

## Evidence and verification rules

1. Prefer source-platform event IDs, exact commit/object IDs, immutable URLs, and content digests.
2. Preserve source timestamps and Oracle observation timestamps separately.
3. Label evidence as `source_reported`, `observer_verified`, or `independently_verified`.
4. A URL or hash identifies evidence; neither alone proves the source is trustworthy or the actor had authority.
5. Record the exact policy ID/version and evaluator version used for a consequential authorization.
6. Record failed, denied, deferred, and rolled-back actions too.
7. Never infer a human operator from a GitHub account attribution.
8. Never label a merge as deployed; deployment requires its own evidence.
9. Do not silently edit an event. Append a correction/superseding event that references the original.
10. Keep secrets and unnecessary personal data out of event payloads.

## Append-only and integrity boundary

The application interface should expose append and read operations, not ordinary update/delete operations. This is an application-level append-only rule; it does **not** by itself make the underlying database immutable or tamper-evident. Stronger guarantees require separately designed access controls, protected backups, signed records or externally anchored hash chains, key custody, and verification procedures.

Use optimistic concurrency or a monotonic per-stream sequence when multiple writers can append to the same subject stream. Consumers must be idempotent. Replaying records to rebuild read projections must never repeat external side effects.

## Decision and execution linkage

For a consequential operation, the evidence chain should be:

`request → decision receipt → capability grant → execution receipt → observed event → verification`

Any missing link is recorded as missing; do not fabricate one. Read-only observations may be recorded without an authorization decision, but the observer identity and read scope still need to be known.

## Minimum merge event example

```json
{
  "schema_version": "0.1",
  "event_id": "evt:github:venice-oracle:pr-1:merged:42fbd4c",
  "event_type": "change.merged",
  "occurred_at": "2026-12-09T23:42:07Z",
  "recorded_at": "2026-12-09T23:42:07Z",
  "subject": {
    "kind": "github_pull_request",
    "repository": "abbotkinney/venice-oracle",
    "number": 1,
    "head_sha": "ff06778b9e8f8190a09bdbbf05998521517dfa79",
    "result_sha": "42fbd4cce18f8823972bccc3332659fe5412668b"
  },
  "actor": {
    "principal": "github:abbotkinney",
    "principal_type": "platform_account",
    "human_operator": "unknown"
  },
  "authority": {
    "basis": "repository_admin_permission plus owner decision D-0005",
    "decision_ref": "D-0005",
    "scope": "historical ratification of PR #1 exact merged head"
  },
  "decision_ref": "D-0005",
  "source": {"system": "github", "event_id": "pull_request:1:merged"},
  "evidence": [
    {"kind": "url", "value": "https://github.com/abbotkinney/venice-oracle/pull/1", "trust": "source_reported"},
    {"kind": "commit", "value": "42fbd4cce18f8823972bccc3332659fe5412668b", "trust": "observer_verified"},
    {"kind": "workflow_run", "value": "48432059374", "trust": "source_reported"}
  ],
  "outcome": {"state": "merged", "verification": "source_and_commit_checked"},
  "review": {"status": "no_independent_review_recorded"},
  "deployment": {"status": "not_deployed"},
  "correlation": {"command_id": null, "causation_id": "D-0005"}
}
```

This example is an illustrative normalized record of the already-documented PR #1 event, not a claim that this JSON event has already been persisted in a runtime event store.

## Acceptance criteria

- Schema validation rejects missing identity, subject, source, outcome, or evidence fields.
- Decision, event, execution, and deployment are represented separately.
- Corrections append a new event referencing the superseded event.
- Duplicate source events are idempotently ingested.
- Conflicting event IDs are rejected.
- A projection can be rebuilt from events without triggering side effects.
- Tests cover unknown actors, missing authority, denied/deferred actions, clock skew, duplicate delivery, and schema evolution.
