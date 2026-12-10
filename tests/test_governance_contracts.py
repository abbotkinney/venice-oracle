import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GovernanceContractTests(unittest.TestCase):
    def load_schema(self, relative):
        with (ROOT / relative).open(encoding="utf-8") as handle:
            return json.load(handle)

    def test_event_schema_requires_authority_and_execution_separation(self):
        schema = self.load_schema("schemas/governance-event.schema.json")
        required = set(schema["required"])
        self.assertTrue({
            "event_id", "event_type", "actor", "authority", "decision_ref",
            "source", "evidence", "outcome", "review", "deployment",
        }.issubset(required))
        self.assertIn("change.merged", schema["properties"]["event_type"]["enum"])
        self.assertIn("execution.completed", schema["properties"]["event_type"]["enum"])
        self.assertIn("not_deployed", schema["properties"]["deployment"]["properties"]["status"]["enum"])

    def test_authority_schema_is_scoped_and_revocable(self):
        schema = self.load_schema("schemas/authority-grant.schema.json")
        required = set(schema["required"])
        self.assertTrue({
            "principal", "issuer", "resource_scope", "allowed_actions",
            "denied_actions", "validity", "delegation", "status", "evidence",
        }.issubset(required))
        self.assertIn("revoked", schema["properties"]["status"]["enum"])
        self.assertIn("expires_at", schema["properties"]["validity"]["required"])

    def test_governance_contract_documents_exist(self):
        for relative in (
            "governance/GOVERNANCE_EVENT_RECORD.md",
            "governance/AUTHORITY_REGISTRY.md",
            "governance/EXECUTION_BOUNDARIES.md",
        ):
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file())
                self.assertGreater((ROOT / relative).stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
