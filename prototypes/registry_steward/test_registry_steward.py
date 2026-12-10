import json,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from prototypes.registry_steward.authority import authorize
from prototypes.registry_steward.steward import RegistrySteward,StewardError
from prototypes.registry_steward.store import EvidenceStore

DATA=Path(__file__).parent/"data"
PRINCIPAL="urn:venice:oracle:agent:registry-steward"
REGISTRY="urn:venice:oracle:registry:local-fixtures"

def grant():
    value=json.loads((DATA/"example-grant.proposed.json").read_text())
    value["status"]="active"
    return value

class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,10,tzinfo=timezone.utc); self.g=grant()
    def check(self):
        return authorize(self.g,principal_id=PRINCIPAL,action="read_registry",
            resource_type="registry",resource_id=REGISTRY,now=self.now)
    def test_valid_scoped_grant(self): self.assertEqual(self.check(),(True,"authorized"))
    def test_missing_grant_denies(self):
        self.assertFalse(authorize(None,principal_id=PRINCIPAL,action="x",resource_type="registry",resource_id=REGISTRY,now=self.now)[0])
    def test_proposed_grant_denies(self):
        self.g["status"]="proposed"; self.assertFalse(self.check()[0])
    def test_revoked_grant_denies(self):
        self.g["revocation_ref"]="urn:revocation:1"; self.assertFalse(self.check()[0])
    def test_expired_grant_denies(self):
        self.g["validity"]["expires_at"]="2026-12-09T00:00:00Z"; self.assertFalse(self.check()[0])
    def test_not_yet_valid_denies(self):
        self.g["validity"]["not_before"]="2026-12-11T00:00:00Z"; self.assertFalse(self.check()[0])
    def test_wrong_principal_denies(self):
        self.assertFalse(authorize(self.g,principal_id="other",action="read_registry",resource_type="registry",resource_id=REGISTRY,now=self.now)[0])
    def test_wrong_resource_denies(self):
        self.assertFalse(authorize(self.g,principal_id=PRINCIPAL,action="read_registry",resource_type="registry",resource_id="other",now=self.now)[0])
    def test_explicit_deny_overrides_allow(self):
        self.g["denied_actions"].append("read_registry"); self.assertFalse(self.check()[0])
    def test_delegation_denies(self):
        self.g["delegation"]["permitted"]=True; self.assertFalse(self.check()[0])
    def test_malformed_grant_denies(self):
        self.g["validity"]={}; self.assertEqual(self.check(),(False,"malformed_grant"))

class StewardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=EvidenceStore(Path(self.temp.name)/"evidence.sqlite3")
        self.steward=RegistrySteward(DATA,self.db,grant(),PRINCIPAL)
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def test_registry_list(self): self.assertEqual(len(self.steward.list_resources()),2)
    def test_successful_fixture_interview_records_draft_and_event(self):
        result=self.steward.interview("urn:venice:oracle:fixture:echo")
        self.assertEqual(result["overall"],"pass"); self.assertEqual(result["status"],"draft")
        self.assertEqual(len(self.db.list_evidence()),1)
        event=self.db.list_events()[0]
        self.assertEqual(event["event_type"],"capability.tested")
        self.assertEqual(event["outcome"]["verification"],"source_reported")
    def test_claimed_but_unsupported_capability_reported(self):
        result=self.steward.interview("urn:venice:oracle:fixture:limited")
        self.assertEqual(result["overall"],"partial_or_failed")
        self.assertEqual(result["failed"],["resources.read"])
    def test_unknown_resource_denies(self):
        with self.assertRaises(StewardError): self.steward.interview("https://unregistered.invalid/mcp")
    def test_fixture_scope_enforced(self):
        g=grant(); g["resource_scope"]=[{"resource_type":"registry","resource_id":REGISTRY}]
        steward=RegistrySteward(DATA,self.db,g,PRINCIPAL)
        with self.assertRaises(StewardError): steward.interview("urn:venice:oracle:fixture:echo")
    def test_proposed_grant_cannot_read(self):
        g=json.loads((DATA/"example-grant.proposed.json").read_text())
        with self.assertRaises(StewardError): RegistrySteward(DATA,self.db,g,PRINCIPAL).list_resources()
    def test_store_replay_is_idempotent_for_same_payload(self):
        obs={"fixture":"echo","result":"pass"}
        one=self.db.append(resource_id="r",observation=obs,actor=PRINCIPAL,authority_id="a")
        two=self.db.append(resource_id="r",observation=obs,actor=PRINCIPAL,authority_id="a")
        self.assertEqual(one,two); self.assertEqual(len(self.db.list_evidence()),1)
        self.assertEqual(len(self.db.list_events()),1)
    def test_no_network_or_external_write_authority_in_sample(self):
        g=grant()
        self.assertNotIn("network_probe",g["allowed_actions"])
        self.assertIn("network_probe",g["denied_actions"])
        self.assertIn("external_write",g["denied_actions"])

if __name__=="__main__": unittest.main()
