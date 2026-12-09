# Venice Oracle → Web4 R6 Adapter Prototype

Experimental, dependency-free Python prototype. It maps a proposed Oracle Governance Decision Record into an R6-shaped request, passes it to an injected policy evaluator, and normalizes the result.

## Run

From this directory:

```sh
python -m unittest -v
```

Python 3.10+; standard library only.

## Minimal use

```python
from venice_web4_adapter import PolicyContext, evaluate_oracle_record

context = PolicyContext(
    effective_role="bridge.repair_operator",
    role_evidence_ref="urn:venice:evidence:role-binding-1",
    consequential=True,
)

def evaluator(r6_request):
    # Replace with a pinned Web4 web4-policy adapter after API/version review.
    return {"decision": "Allow", "winning_norm": "repair-derived-index"}

result = evaluate_oracle_record(oracle_record, context, evaluator)
```

## Safety boundary

- The trusted role resolver supplies `effective_role`; requester_type is not authority.
- A consequential Allow without a matched norm is deferred, guarding against Web4 policy's documented no-norm default-Allow behavior.
- Low-risk unmatched Allow is possible only for an explicitly configured operation allowlist.
- Deny remains Deny; Warn/Escalate become Defer.
- A normalized `permit` is a decision result only. This prototype never issues an execution capability or verifies signatures.
- No Web4 dependency is installed or imported. The evaluator is an interface seam for later pinned integration.

See [the integration assessment](../../governance/WEB4_INTEGRATION_ASSESSMENT.md).
