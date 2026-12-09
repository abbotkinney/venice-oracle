import unittest

from venice_web4_adapter import (
    PolicyContext,
    RecordError,
    evaluate_oracle_record,
    map_oracle_record_to_r6,
)


def sample_record():
    return {
        "decision_version": "oracle.decision/0.1",
        "decision_id": "urn:venice:decision:test-1",
        "request": {
            "request_id": "urn:venice:request:test-1",
            "requester_id": "urn:venice:agent:agent03",
            "requester_type": "agent",
            "operation": "infra.repair.derived_index",
            "resource_scope": ["urn:venice:namespace:bridge01"],
            "audience": ["urn:venice:service:srr"],
            "purpose": "rebuild-derived-index",
        },
        "policy": {
            "policy_id": "urn:venice:policy:repair",
            "policy_version": "0.1.0",
            "policy_digest": "sha256:fixture",
        },
    }


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.context = PolicyContext(
            effective_role="bridge.repair_operator",
            role_evidence_ref="urn:venice:evidence:role-binding-1",
            consequential=True,
        )

    def test_maps_oracle_fields_into_r6_shape(self):
        mapped = map_oracle_record_to_r6(sample_record(), self.context)
        self.assertEqual(mapped["role"], "bridge.repair_operator")
        self.assertEqual(mapped["action"], "infra.repair.derived_index")
        self.assertEqual(mapped["resource"]["scope"], ["urn:venice:namespace:bridge01"])
        self.assertEqual(mapped["payload"]["policy_version"], "0.1.0")

    def test_does_not_trust_requester_type_as_role(self):
        with self.assertRaises(RecordError):
            map_oracle_record_to_r6(
                sample_record(),
                PolicyContext(None, None, consequential=True),
            )

    def test_explicit_deny_is_preserved(self):
        result = evaluate_oracle_record(
            sample_record(), self.context,
            lambda _: {"decision": "Deny", "winning_norm": "repair-deny"},
        )
        self.assertEqual(result["outcome"], "deny")
        self.assertFalse(result["execution_capability_issued"])

    def test_unmatched_default_allow_defers_for_consequential_action(self):
        result = evaluate_oracle_record(
            sample_record(), self.context,
            lambda _: {"decision": "Allow", "winning_norm": None},
        )
        self.assertEqual(result["outcome"], "defer")
        self.assertEqual(result["reason_code"], "NO_MATCHING_POLICY_NORM")

    def test_matched_allow_can_become_decision_permit_not_capability(self):
        result = evaluate_oracle_record(
            sample_record(), self.context,
            lambda _: {"decision": "Allow", "winning_norm": "repair-derived-index"},
        )
        self.assertEqual(result["outcome"], "permit")
        self.assertFalse(result["execution_capability_issued"])

    def test_warn_and_escalate_never_grant(self):
        for decision in ("Warn", "Escalate"):
            result = evaluate_oracle_record(
                sample_record(), self.context,
                lambda _, d=decision: {"decision": d, "escalation": "supervisor"},
            )
            self.assertEqual(result["outcome"], "defer")

    def test_open_low_risk_requires_explicit_allowlist(self):
        record = sample_record()
        record["request"]["operation"] = "discovery.read.public"
        context = PolicyContext(
            effective_role="community.reader",
            role_evidence_ref="urn:venice:evidence:role-binding-2",
            consequential=False,
            open_operation_classes=frozenset({"discovery.read.public"}),
        )
        result = evaluate_oracle_record(
            record, context, lambda _: {"decision": "Allow", "winning_norm": None}
        )
        self.assertEqual(result["outcome"], "permit")
        self.assertEqual(result["reason_code"], "EXPLICIT_OPEN_OPERATION")

    def test_unlisted_unmatched_allow_defers(self):
        context = PolicyContext(
            effective_role="community.reader",
            role_evidence_ref="urn:venice:evidence:role-binding-2",
            consequential=False,
        )
        result = evaluate_oracle_record(
            sample_record(), context,
            lambda _: {"decision": "Allow", "winning_norm": None},
        )
        self.assertEqual(result["outcome"], "defer")

    def test_missing_required_request_field_rejected(self):
        record = sample_record()
        del record["request"]["audience"]
        with self.assertRaises(RecordError):
            map_oracle_record_to_r6(record, self.context)


if __name__ == "__main__":
    unittest.main()
