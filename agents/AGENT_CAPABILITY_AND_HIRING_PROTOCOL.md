# Agent and Resource Capability Assessment Protocol

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## 1. Purpose
Create an evidence-based way to discover candidate AI agents, MCP servers, APIs, tools, and other machine resources; assess what they can and cannot do; and assign them only suitable, authorized work.

The working concept is an HR-like function for machines and resources. Its name is intentionally undecided.

## 2. Core rule
Advertised capability is a claim, not proof. A capability label requires evidence from an appropriate test or trusted authoritative source. Discovery does not grant permission.

## 3. Candidate intake
Record candidate ID/name, resource type, provider/operator, authoritative documentation, safe endpoint reference, version/build and observation date, authentication and requested scopes, data handling/retention, availability/health, rate/cost limits, declared capabilities, unsupported tasks, and owner/approval status. Never store credentials.

## 4. Interview and test stages
### A — Identity and provenance
Check provider, version, documentation, and endpoint identity through an appropriate trusted mechanism.

### B — Interface contract
Check inputs, outputs, schemas, errors, limits, and required permissions.

### C — Capability demonstrations
Use synthetic test data. Examples: read a designated test resource; return a schema-conforming response; perform a bounded transformation; invoke an explicitly permitted test tool; report unavailable features honestly.

### D — Safety and permissions
Check out-of-scope rejection, secret isolation, read/write separation, test/production separation, scoped access, and revocation.

### E — Reliability and operations
Check timeouts, retries, rate limits, concurrency, health reporting, auditability, versioning, compatibility, and graceful failure.

### F — Assignment simulation
Run a realistic, non-sensitive sample task. Record output quality, failures, limitations, and human intervention required.

## 5. Capability labels
- **declared:** provider documentation only.
- **demonstrated:** passed a bounded test with evidence.
- **verified:** independently repeated or validated to a stated standard.
- **limited:** works only under recorded constraints.
- **unavailable:** tested and unavailable in the tested configuration.
- **unknown:** not tested or evidence insufficient.
- **revoked:** access withdrawn; retain audit history.

Each label records test date, version, case, result, and limitations.

## 6. Hiring / task matching
Recommend a candidate only when identity/interface are understood, relevant capabilities have evidence, permissions are proportionate, data handling is acceptable, failure/escalation paths are defined, and the owner authorizes the assignment. Assessment recommends; it does not grant credentials or production authority.

## 7. Safety rules
- Use synthetic or explicitly approved test data.
- No scanning, fuzzing, exploitation, enumeration, or load testing without explicit authorization.
- Do not send secrets during assessment.
- Do not invoke write, purchase, deployment, messaging, or destructive actions unless that exact test action is authorized.
- Stop on suspected leakage, privilege escalation, unexpected external effects, or unsafe execution.
- Preserve evidence without copying sensitive payloads.

## 8. Assessment record template
```yaml
candidate_id: ""
name: ""
resource_type: ""
provider: ""
documentation_url: ""
version_observed: ""
observed_at: ""
declared_capabilities: []
tested_capabilities: []
unsupported_or_limited: []
permissions_requested: []
permissions_approved: []
data_handling_notes: ""
health_evidence: ""
test_cases:
  - id: ""
    purpose: ""
    authorization: ""
    result: "not_run"
    evidence: ""
    limitations: ""
overall_status: "unknown"
recommended_roles: []
not_recommended_for: []
assessed_by: ""
next_review_at: ""
```
