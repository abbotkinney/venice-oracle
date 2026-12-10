# Venice Oracle

**Governance foundation:** 0.1.1  
**Runtime prototype:** 0.3.0 — Offline Registry Steward  
**Status:** PROPOSED — NOT RATIFIED

Venice Oracle is the cross-project governance, shared institutional-memory, registry, and coordination layer for the Venice ecosystem.

## Start here
1. [AI Client Handoff](governance/HANDOFF_FOR_AI_CLIENTS.md)
2. [System of Record](governance/SYSTEM_OF_RECORD.md)
3. [Project Registry](registry/PROJECTS.md)
4. [Governance Decision Log](governance/DECISION_LOG.md)
5. [Governance Decision Record Contract](governance/GOVERNANCE_DECISION_RECORD.md)
6. [Assertion Envelope Contract](governance/ASSERTION_ENVELOPE.md)
7. [Web4 Integration Assessment](governance/WEB4_INTEGRATION_ASSESSMENT.md)
8. [Web4 R6 Adapter Prototype](prototypes/web4_adapter/README.md)
9. [Agent and Resource Capability Assessment](agents/AGENT_CAPABILITY_AND_HIRING_PROTOCOL.md)
10. [Resource and MCP Registry](registry/RESOURCES_AND_MCP.md)
11. [Change and Verification Ledger](audit/CHANGE_AND_VERIFICATION_LEDGER.md)
12. [Governance Event Record Contract](governance/GOVERNANCE_EVENT_RECORD.md)
13. [Authority Registry](governance/AUTHORITY_REGISTRY.md)
14. [Execution Boundaries and First Runtime](governance/EXECUTION_BOUNDARIES.md)
15. [Governance Event JSON Schema](schemas/governance-event.schema.json)
16. [Authority Grant JSON Schema](schemas/authority-grant.schema.json)
17. [Offline Registry Steward prototype](prototypes/registry_steward/README.md)
18. [Oracle Operating Model](governance/ORACLE_OPERATING_MODEL.md)
19. [Main Oracle Workspace Wireframe](wireframes/MAIN_ORACLE_WORKSPACE.md)
20. [Oracle Groundwork and Proposals](groundwork/README.md)

## Operating model
Project repositories remain authoritative for their own code. Designated protocol repositories remain authoritative for protocol specifications. Oracle indexes and governs cross-project records; it is not a required runtime dependency for local Venice network services.

## Executable roadmap

The first executable role is a local, offline Registry Steward. It reads a versioned fixture registry, interviews deterministic in-process synthetic MCP fixtures, checks explicit scoped grants, and appends draft observations plus governance events to local SQLite. It does not connect to live MCP endpoints, arbitrary LAN hosts, or the internet. It has no external write, merge, deployment, credential, evidence-promotion, or policy-grant authority.

The runtime is on branch runtime/oracle-0.3-registry-steward, stacked on governance/event-authority-contracts. See the [prototype instructions](prototypes/registry_steward/README.md) and [execution boundaries](governance/EXECUTION_BOUNDARIES.md).

## Authority and status
The imported Venice Project AI Client Handoff v0.1.1 and System of Record Rules v0.1.1 retain their source-document status as Active handoff and Active policy. Oracle-specific governance additions and the Web4 integration assessment remain proposed until ratified by the project owner. The adapter prototype does not change that status or authorize production privileges or protocol changes.

Never commit secrets or sensitive credentials.
