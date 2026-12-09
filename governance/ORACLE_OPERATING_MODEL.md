# Venice Oracle operating model

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## 1. Mission and non-mission

Oracle coordinates cross-project records, evidence, governance decisions, capability assessments and federation. It is not an infallible truth oracle, global identity provider, universal policy authority, or mandatory dependency for local services.

## 2. Epistemic status

Every material record must distinguish:
- proposed / hypothesis;
- owner-reported;
- source-observed;
- tested;
- independently reviewed;
- verified against a named standard or reproducible procedure;
- merged;
- deployed;
- retired or superseded.

A statement may be well-supported but still wrong. Store evidence and correction paths rather than declaring permanent truth.

## 3. Evidence-first decisions

Consequential decisions should reference:
- the exact request and requester;
- authenticated identity and role/delegation evidence;
- policy ID, version, digest and activation epoch;
- applicable rule/norm and evaluator version;
- source/evidence references and freshness;
- scope, audience, constraints, expiry and revocation state;
- decision, reason, conditions and escalation;
- execution receipt and observed outcome.

If authority, policy coverage, evidence freshness or target identity is uncertain, defer. Do not infer permission from a model's answer, reputation, trust tensor or successful test.

## 4. Model and tool plurality

Maintain task-specific model/tool capability records. Route work based on demonstrated results, cost, latency, privacy, reliability and task fit. Keep independent outputs and disagreement evidence. Never let a single model rewrite canonical records without validation and authorized workflow.

## 5. Federation and local-first behavior

Local services continue within their own authority and offline budgets. Federation shares only explicitly scoped records. Conflicts are retained, not silently overwritten. Each peer can suspend or leave. Sync must be idempotent, version-aware and auditable.

## 6. Reversible operations and escalation

Prefer read-only inspection, dry runs, backups, staged changes, bounded writes and rollback. Human approval is required where the source handoff, project owner or policy requires it. Authorization to implement code does not automatically authorize merge, deployment, credential creation or destructive operations.

## 7. Security and privacy

Least privilege, secret exclusion, data minimization, scoped retention, key rotation, revocation, audit access controls, and explicit data classification. Do not place secrets or sensitive personal data in the registry, logs, test fixtures or prompts.

## 8. Reliability and learning

Track health separately from evidence freshness and governance validity. Test negative paths and partial failures. Treat a safe defer, failed test, rollback or documented limitation as useful system information. Update capability assessments only with dated evidence.
