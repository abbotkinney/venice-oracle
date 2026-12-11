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

12. [Oracle Operating Model](governance/ORACLE_OPERATING_MODEL.md)
13. [Main Oracle Workspace Wireframe](wireframes/MAIN_ORACLE_WORKSPACE.md)
14. [Oracle Groundwork and Proposals](groundwork/README.md)
15. [Oracle 0.2 Assertion Store Prototype](prototypes/oracle_store/README.md)
16. [Assertion Store 0.2 Groundwork](groundwork/ASSERTION_STORE_0.2.md)
17. [Oracle 0.4 Federation Foundation](groundwork/ORACLE_0.4_FEDERATION_FOUNDATION.md)
18. [Federation Runtime Prototype](prototypes/federation/README.md)
19. [Kernel SRR Compatibility Facade](prototypes/srr/README.md)
20. [RP13E–Oracle Federation Adapter Contract](groundwork/RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md)

## Operating model
Project repositories remain authoritative for their own code. Designated protocol repositories remain authoritative for protocol specifications. Oracle indexes and governs cross-project records; it is not a required runtime dependency for local Venice network services.

## Scope
This repository contains governance documentation, registries, an experimental local Web4 R6 mapping prototype, the Oracle 0.2 canonical assertion-envelope store, a Kernel-compatible SRR facade, and an Oracle 0.4 signed federation prototype. The federation prototype uses Ed25519 and scoped synchronization in software tests; it is not production key custody, a global trust authority, a distributed consensus service, a capability issuer, or a deployed network integration. All prototypes remain non-production and do not grant execution or radio authority.

## Authority and status
The imported Venice Project AI Client Handoff v0.1.1 and System of Record Rules v0.1.1 retain their source-document status as Active handoff and Active policy. Oracle-specific governance additions and the Web4 integration assessment remain proposed until ratified by the project owner. The adapter prototype does not change that status or authorize production privileges or protocol changes.

Never commit secrets or sensitive credentials.
