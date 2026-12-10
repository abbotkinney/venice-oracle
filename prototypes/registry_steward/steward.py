"""Offline Registry Steward: local registry + deterministic synthetic fixtures only."""
import json
from pathlib import Path
from typing import Any
from .authority import authorize
from .store import EvidenceStore

ACTIONS = {"registry.read":"read_registry","fixture.interview":"run_fixture","evidence.append_draft":"append_draft"}

class StewardError(RuntimeError): pass

class RegistrySteward:
    def __init__(self, data_dir: str | Path, store: EvidenceStore,
                 grant: dict[str, Any] | None, principal_id: str):
        self.data_dir=Path(data_dir); self.store=store; self.grant=grant; self.principal_id=principal_id
        self.registry=self._load("registry.json"); self.fixtures=self._load("fixtures.json")

    def _load(self,name: str) -> dict[str,Any]:
        try: value=json.loads((self.data_dir/name).read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as exc: raise StewardError(f"cannot load local {name}: {exc}") from exc
        if not isinstance(value,dict): raise StewardError(f"{name} must contain a JSON object")
        return value

    def _require(self,action: str,resource_type: str,resource_id: str) -> None:
        allowed,reason=authorize(self.grant,principal_id=self.principal_id,action=action,
            resource_type=resource_type,resource_id=resource_id)
        if not allowed: raise StewardError("authorization denied: "+reason)

    def list_resources(self) -> list[dict[str,Any]]:
        self._require(ACTIONS["registry.read"],"registry",self.registry["registry_id"])
        resources=self.registry.get("resources")
        if not isinstance(resources,list): raise StewardError("registry resources must be a list")
        return resources

    def interview(self,resource_id: str) -> dict[str,Any]:
        resources={r["resource_id"]:r for r in self.list_resources()}
        resource=resources.get(resource_id)
        if resource is None: raise StewardError("resource is not registered")
        fixture_id=resource.get("fixture_id")
        fixture=self.fixtures.get("fixtures",{}).get(fixture_id)
        if not isinstance(fixture,dict): raise StewardError("resource has no known synthetic fixture")
        self._require(ACTIONS["fixture.interview"],"fixture",fixture_id)
        # In-process declarative fixture: no network, subprocess, shell, or tool invocation.
        claims=set(fixture.get("claimed_capabilities",[]))
        tested=set(fixture.get("fixture_capabilities",[]))
        expected=set(fixture.get("expected_capabilities",[]))
        checks={name:name in tested for name in sorted(expected|claims)}
        observation={"fixture_id":fixture_id,"fixture_version":fixture.get("version","unknown"),
          "method":"in_process_synthetic_fixture","claimed_capabilities":sorted(claims),
          "observed_capabilities":sorted(tested),"checks":checks,
          "passed":sorted(name for name in expected if name in tested),
          "failed":sorted(name for name in expected if name not in tested),
          "overall":"pass" if expected <= tested else "partial_or_failed",
          "limitations":["synthetic fixture only","not a live MCP endpoint",
                         "does not establish identity, authority, or production reliability"]}
        self._require(ACTIONS["evidence.append_draft"],"registry",self.registry["registry_id"])
        evidence_id=self.store.append(resource_id=resource_id,observation=observation,
            actor=self.principal_id,authority_id=self.grant["authority_id"])
        return {"evidence_id":evidence_id,**observation,"status":"draft"}
