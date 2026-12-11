# Venice Oracle

**Governance foundation:** 0.1.1  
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

17. [Oracle Operating Model](governance/ORACLE_OPERATING_MODEL.md)
18. [Main Oracle Workspace Wireframe](wireframes/MAIN_ORACLE_WORKSPACE.md)
19. [Oracle Groundwork and Proposals](groundwork/README.md)
20. [Federation Foundation 0.4](docs/FEDERATION_FOUNDATION_0.4.md)
21. [Oracle Status Dashboard](dashboard/index.html)

## Federation runtime and status

- [Federation Foundation 0.4](docs/FEDERATION_FOUNDATION_0.4.md)
- [Read-only Oracle status dashboard](dashboard/index.html)
- Runtime package: venice_oracle/
- Local status service: python -m venice_oracle.server --db ./venice-oracle.sqlite --local-peer-id peer:local --owner-principal-id owner:local

Oracle is the canonical store for peer identities, federation membership, scoped authority grants, persistent assertions, reverse relationships, and lifecycle events. RP13E/R-LINK remains a transport provider. The local status page is read-only and loopback-only; it is not a public enrollment or admin endpoint. The federation runtime is an implementation foundation under review, not a production-ready deployment.

## Operating model
Project repositories remain authoritative for their own code. Designated protocol repositories remain authoritative for protocol specifications. Oracle indexes and governs cross-project records; it is not a required runtime dependency for local Venice network services.

## Scope
This repository contains governance documentation, registries, an experimental local Web4 R6 mapping prototype, and an experimental local-first federation runtime. The runtime includes persistent SQLite records, Ed25519 peer/assertion verification, scoped authority checks, and a loopback-only read-only status API. It is not a production federation service, public enrollment system, distributed consensus layer, external action runner, or deployed integration.

## Executable roadmap

The first runtime target is a local, read-only Registry Steward: inspect approved registries, probe explicitly allowlisted endpoints, run synthetic capability fixtures, and append draft observations. It has no external write, merge, deployment, credential, or policy-grant authority. See [Execution Boundaries](governance/EXECUTION_BOUNDARIES.md). The contracts and CI checks are being developed on `governance/event-authority-contracts`; they are not yet merged or ratified.

## Authority and status
The imported Venice Project AI Client Handoff v0.1.1 and System of Record Rules v0.1.1 retain their source-document status as Active handoff and Active policy. Oracle-specific governance additions and the Web4 integration assessment remain proposed until ratified by the project owner. The adapter prototype does not change that status or authorize production privileges or protocol changes.

Never commit secrets or sensitive credentials.
