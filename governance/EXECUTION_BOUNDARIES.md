# Oracle Execution Boundaries

**Version:** 0.1  
**Status:** PROPOSED — requires owner ratification  
**Related:** [Authority Registry](AUTHORITY_REGISTRY.md), [Governance Event Record Contract](GOVERNANCE_EVENT_RECORD.md), [Oracle Operating Model](ORACLE_OPERATING_MODEL.md)

## First executable role: Registry Steward

The first useful Oracle runtime is a read-only Registry Steward. Its job is to observe, test safely, and produce evidence-backed draft records—not to control the Venice ecosystem.

### Stage 0 — Offline fixture runner

- Reads a local, versioned fixture catalogue.
- Runs deterministic tests against mock MCP servers and sample resource manifests.
- Records capability claims, test inputs, outputs, limits, and reproducibility metadata.
- Cannot reach the public internet or arbitrary LAN hosts.
- Writes only to a local draft evidence store.

### Stage 1 — Registered-resource observer

After the fixture runner is reviewed:
- Reads Oracle's approved resource registry.
- Performs bounded health/metadata checks against exact registered endpoints.
- Uses explicit allowlists, timeouts, response-size limits, and per-target rate limits.
- Does not follow redirects to unregistered hosts.
- Does not send credentials or invoke mutating methods.
- Records source, timestamp, observed status, and evidence freshness.

### Stage 2 — Human-approved task matching

- Compares a task's declared requirements against tested resource capabilities.
- Reports evidence, gaps, uncertainty, cost/latency/privacy constraints, and alternatives.
- Produces a recommendation or draft assignment only.
- A human or separately authorized policy engine approves any assignment with consequences.

### Stage 3 — Narrow write capability

Only after separate review and explicit owner authorization:
- Allow specific, typed writes to Oracle-owned records.
- Require an authorization decision and execution receipt.
- Use idempotency keys, bounded payloads, backups, and rollback/compensation plans.
- Never generalize this into arbitrary external write access.

### Stage 4 — External action adapters

Repository, deployment, messaging, network, and other write-capable adapters are separate capability packages. Each requires:
- Exact target and action scope.
- Authenticated executor identity.
- Independent policy evaluation.
- Human approval where required.
- Dry-run output and risk classification.
- Execution receipt and post-action verification.
- Revocation and rollback/compensation behavior.

## First authority grant recommendation

Grant the Registry Steward only the following initial permissions after owner ratification:

| Permission | Initial setting |
|---|---|
| Read approved Oracle registries | Allow |
| Read public metadata from allowlisted endpoints | Allow |
| Probe health on allowlisted endpoints | Allow, rate-limited |
| Run synthetic capability fixtures | Allow |
| Append draft observations to Oracle-owned store | Allow, schema-validated |
| Promote draft to verified/canonical | Deny |
| Write to external systems | Deny |
| Merge, deploy, alter settings or credentials | Deny |
| Discover arbitrary hosts or scan networks | Deny |

The initial runtime should run locally, with a visible configuration file and an emergency stop. It should not be a required dependency for Venice Bridge or other local services.

## Release gates for executable status

Oracle may be called an executable Registry Steward only when:
1. The event and authority schemas are implemented and validated by tests.
2. A local runtime can load the approved registry and fixture catalogue.
3. The authorization check fails closed on missing, expired, revoked, mismatched, or stale grants.
4. Every probe and draft write produces a governance event.
5. The runtime has no external write adapter enabled.
6. Negative tests prove it cannot access unregistered targets or invoke mutation.
7. A human can inspect, export, and revoke its local authority configuration.
8. The runtime is reproducible from documented build/run instructions.

"Executable" means it can perform its defined bounded operations. It does not mean autonomous authority over the Venice ecosystem.
