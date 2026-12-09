# Evidence, uncertainty and model evaluation groundwork

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED

## Evidence model

An assertion is not a fact merely because an AI generated it or Oracle stored it. Preserve at least:

- claim identifier and exact claim;
- subject, predicate, object and vocabulary/version where applicable;
- issuer/author and authority basis;
- source references and source type;
- observed, issued, valid-from, valid-until and recorded timestamps;
- scope, namespace and audience;
- method: self-report, documentation, direct observation, test, independent replication, signed attestation;
- confidence rationale, not only a bare number;
- corroborating and contradicting evidence;
- model/tool/version/configuration when generated or evaluated;
- status: unverified, supported, contested, stale, superseded, withdrawn;
- correction and supersession links.

Do not collapse source credibility, claim confidence, model capability, identity assurance and authorization into one score.

## Model success registry

Record successful model use as a bounded experiment:

- task and expected output/acceptance rubric;
- model/provider/version and any routing/fallback;
- system/developer prompt and tool versions where safely recordable;
- input class and sanitized fixture hash;
- temperature/decoding and relevant configuration;
- tool access and permission scope;
- run date, latency, cost/resource use;
- output, tests, reviewer and outcome;
- failure modes, uncertainty, retries and human intervention;
- reproducibility and independent replication status.

A model may be excellent at one task and poor at another. Capability profiles are task-, version-, context- and configuration-specific. Model popularity, self-description, or one successful run is not proof.

## Multi-model and disagreement handling

- Use independent models or tools when their failure modes are meaningfully different.
- Do not count correlated models as independent witnesses.
- Preserve each candidate answer and its evidence before adjudication.
- Compare claims against authoritative sources and executable tests.
- Represent disagreement explicitly; do not average incompatible policy decisions.
- Escalate high-impact unresolved disagreement.
- Prefer deterministic tests and source verification over majority vote.
- Track calibration: when confidence is expressed, compare it to observed accuracy on representative tasks.

## Capability labels

- **declared:** claimed by a provider or agent.
- **demonstrated:** passed a bounded, recorded test.
- **verified:** independently repeated or validated against an explicit standard.
- **limited:** works only under documented conditions.
- **unavailable:** tested and unavailable in the observed configuration.
- **unknown:** insufficient evidence.
- **revoked:** authority/access withdrawn; retain audit history.

## Test ladder

1. Schema and interface conformance.
2. Golden fixtures and deterministic regression.
3. Adversarial/negative cases, including prompt injection and malformed inputs.
4. Permission boundary and secret-handling tests.
5. Reliability, timeout, retry and partial failure.
6. Benchmark on representative task sets, including hard negatives.
7. Independent replication and drift checks.
8. Human review for high-impact or ambiguous outcomes.

Benchmark results must include denominators, failure rates and exclusions. Never publish only the best run.

## Decision posture

For low-impact reversible work, bounded experimentation is useful. For consequential, privacy-sensitive, financial, destructive or externally visible actions, require stronger evidence, explicit scoped authority and human review as policy dictates. A defer is a valid successful safety outcome, not a system failure.
