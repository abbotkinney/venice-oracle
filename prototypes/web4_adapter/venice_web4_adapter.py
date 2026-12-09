"""Experimental Oracle Governance Decision Record -> Web4 R6 adapter.

This module is a mapping and policy-boundary prototype, not a production
authorization service. It does not verify signatures, issue capabilities,
or import Web4 packages.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping


class RecordError(ValueError):
    """Oracle decision record is incomplete or malformed."""


@dataclass(frozen=True)
class PolicyContext:
    # Supplied by a trusted role/authority resolver, never copied from the
    # requester's self-declared requester_type or metadata.
    effective_role: str | None
    role_evidence_ref: str | None
    consequential: bool
    open_operation_classes: frozenset[str] = frozenset()


def map_oracle_record_to_r6(
    record: Mapping[str, Any], context: PolicyContext
) -> dict[str, Any]:
    """Map a Governance Decision Record to an R6-shaped request object."""
    request = record.get("request")
    policy = record.get("policy")
    if not isinstance(request, Mapping) or not isinstance(policy, Mapping):
        raise RecordError("record must contain request and policy objects")

    required = ("request_id", "requester_id", "operation", "resource_scope", "audience")
    missing = [key for key in required if key not in request or request[key] in (None, "", [])]
    if missing:
        raise RecordError("missing request fields: " + ", ".join(missing))
    if not isinstance(request["resource_scope"], list) or not isinstance(request["audience"], list):
        raise RecordError("resource_scope and audience must be arrays")

    required_policy = ("policy_id", "policy_version", "policy_digest")
    missing_policy = [key for key in required_policy if not policy.get(key)]
    if missing_policy:
        raise RecordError("missing policy fields: " + ", ".join(missing_policy))
    if not context.effective_role:
        raise RecordError("trusted effective_role is required; requester labels are not authority")

    return {
        "role": context.effective_role,
        "action": request["operation"],
        "payload": {
            "request_id": request["request_id"],
            "requester_id": request["requester_id"],
            "purpose": request.get("purpose"),
            "requested_at": request.get("requested_at"),
            "audience": list(request["audience"]),
            "policy_id": policy["policy_id"],
            "policy_version": policy["policy_version"],
            "policy_digest": policy["policy_digest"],
            "role_evidence_ref": context.role_evidence_ref,
        },
        "resource": {
            "scope": list(request["resource_scope"]),
            "references": request.get("resource_refs", []),
        },
    }


def normalize_evaluation(
    r6_request: Mapping[str, Any],
    evaluation: Mapping[str, Any],
    context: PolicyContext,
) -> dict[str, Any]:
    """Normalize policy output without allowing uncovered default-Allow grants."""
    decision = str(evaluation.get("decision", "Indeterminate")).lower()
    matched_norm = evaluation.get("winning_norm") or evaluation.get("matched_norm")
    escalation = evaluation.get("escalation")
    operation = str(r6_request["action"])

    if decision == "deny":
        outcome, reason = "deny", "POLICY_DENY"
    elif decision in ("warn", "escalate"):
        outcome, reason = "defer", "POLICY_REVIEW_REQUIRED"
    elif decision == "allow":
        explicit_open = operation in context.open_operation_classes
        covered = bool(matched_norm) or explicit_open
        if context.consequential and not matched_norm:
            outcome, reason = "defer", "NO_MATCHING_POLICY_NORM"
        elif not covered:
            outcome, reason = "defer", "POLICY_COVERAGE_NOT_ESTABLISHED"
        elif not r6_request.get("role") or not r6_request["payload"].get("role_evidence_ref"):
            outcome, reason = "defer", "ROLE_EVIDENCE_MISSING"
        else:
            outcome, reason = "permit", "MATCHED_POLICY_NORM" if matched_norm else "EXPLICIT_OPEN_OPERATION"
    else:
        outcome, reason = "indeterminate", "UNKNOWN_POLICY_RESULT"

    return {
        "adapter_version": "venice-web4-adapter/0.1.0",
        "outcome": outcome,
        "reason_code": reason,
        "operation": operation,
        "request_id": r6_request["payload"]["request_id"],
        "r6_request": dict(r6_request),
        "policy_evaluation": {
            "decision": evaluation.get("decision"),
            "winning_norm": matched_norm,
            "escalation": escalation,
        },
        "execution_capability_issued": False,
        "cryptographic_verification_performed": False,
    }


def evaluate_oracle_record(
    record: Mapping[str, Any],
    context: PolicyContext,
    evaluator: Callable[[dict[str, Any]], Mapping[str, Any]],
) -> dict[str, Any]:
    """Map, evaluate, and normalize one Oracle record."""
    r6_request = map_oracle_record_to_r6(record, context)
    result = evaluator(r6_request)
    if not isinstance(result, Mapping):
        raise TypeError("evaluator must return a mapping")
    return normalize_evaluation(r6_request, result, context)
