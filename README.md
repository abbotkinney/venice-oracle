# Venice Oracle

**Governance foundation:** 0.1.1  
**Federation implementation:** 0.4 prototype  
**Status:** proposed / under review — not ratified, not deployed

Venice Oracle is the cross-project governance, institutional-memory, registry, and federation system of record for the Venice ecosystem.

## Start here

1. [AI Client Handoff](governance/HANDOFF_FOR_AI_CLIENTS.md)
2. [System of Record](governance/SYSTEM_OF_RECORD.md)
3. [Project Registry](registry/PROJECTS.md)
4. [Governance Decision Log](governance/DECISION_LOG.md)
5. [Governance Decision Record Contract](governance/GOVERNANCE_DECISION_RECORD.md)
6. [Assertion Envelope Contract](governance/ASSERTION_ENVELOPE.md)
7. [Oracle Operating Model](governance/ORACLE_OPERATING_MODEL.md)
8. [Change and Verification Ledger](audit/CHANGE_AND_VERIFICATION_LEDGER.md)
9. [Oracle Groundwork and Roadmap](groundwork/README.md)
10. [Web4 Integration Assessment](governance/WEB4_INTEGRATION_ASSESSMENT.md)
11. [Web4 R6 Adapter Prototype](prototypes/web4_adapter/README.md)
12. [Agent and Resource Capability Assessment](agents/AGENT_CAPABILITY_AND_HIRING_PROTOCOL.md)
13. [Resource and MCP Registry](registry/RESOURCES_AND_MCP.md)
14. [Main Oracle Workspace](wireframes/MAIN_ORACLE_WORKSPACE.md)
15. [System Flow](wireframes/SYSTEM_FLOW.md)

## Oracle 0.4 federation

- [Federation Foundation](groundwork/ORACLE_0.4_FEDERATION_FOUNDATION.md)
- [Federation Runtime](prototypes/federation/README.md)
- [Canonical Assertion Store](prototypes/oracle_store/README.md)
- [Canonical SQLite Schema v1](prototypes/oracle_store/schema.sql)
- [Persistent Authority Registry](prototypes/oracle_store/authority.py)
- [Kernel SRR Compatibility Facade](prototypes/srr/README.md)
- [Authority Grant Schema](schemas/authority-grant.schema.json)
- [Governance Event Schema](schemas/governance-event.schema.json)
- [Federation Message Schema](schemas/federation-message-0.1.schema.json)
- [RP13E / CHIRP Adapter Contract](groundwork/RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md)
- [Oracle Project Status Index and Local Dashboard](dashboard/index.html)
- [Static Status Data](dashboard/project-status.json)

Oracle owns canonical assertion envelopes, reverse relationships, peer identity pins, bilateral federation agreements, membership, scoped authority grants, provenance, lifecycle history, and synchronization receipts. RP13E/R-LINK owns CHIRP and transport framing. Kernel/L-Web consumes namespace-scoped read contracts and retains its own resource/execution authority.

## Run the local prototypes

From the repository root, install the prototype dependencies:

```sh
python -m pip install -r requirements-federation.txt
```

Run the assertion-store and authority tests:

```sh
cd prototypes/oracle_store
python -m unittest -v
cd ../..
```

Run SRR compatibility and two-node federation tests:

```sh
python -m unittest discover -s prototypes/srr -p 'test_*.py' -v
python -m unittest discover -s prototypes/federation -p 'test_*.py' -v
```

Start the local read-only status dashboard:

```sh
python -m prototypes.federation.status --db ./venice-oracle.sqlite --port 8766
```

Open **http://127.0.0.1:8766/**. The status service binds only to loopback, opens the database read-only, and exposes no mutation or enrollment routes. The same page has a committed static project-status fallback in `dashboard/project-status.json`; it can be hosted as a static page when GitHub Pages or another static host is enabled. No public dashboard deployment is configured by this PR.

## Authority and security boundaries

- Remote peer keys are pinned out-of-band. Unknown, stale, key-mismatched, or revoked peers are rejected.
- Local peer identity, peer pins, bilateral agreements, memberships, namespace scopes, and revocation state persist in the same SQLite database.
- Federated/SRR assertion writes, namespace-scoped reads, federation export/import, peer revocation, and lifecycle revocation require exact, active, unexpired authority grants. Terminal lifecycle export also requires a matching governance receipt whose retained grant was valid at event time. Grants are schema-validated, immutable in scope, and their grant/expiry/revocation events are appended to the governance event ledger. Low-level unsigned store inserts remain local-only and cannot be exported.
- The configured local owner principal is a bootstrap trust boundary tied to local configuration and database access; it is not cryptographic proof of the human operator.
- Challenge/response is schema-validated, expires after 60 seconds, and is admission-bounded (1,024 global pending, 8 inbound per peer, 4 outbound per peer).
- Each federated assertion carries an origin-node signature. The transfer bundle also carries a sender signature. Relays preserve and verify the original node signature; signatures establish node attribution and message integrity, not the truth of a claim.
- Federation membership and assertions do not issue capabilities, Phonecian leases, radio transmit rights, relay rights, resource access, or execution authority.
- Imported assertions remain claims. Conflicts are preserved for explicit review; there is no automatic last-write-wins.
- The status dashboard is local and read-only. It is not a public admin or enrollment surface.

## CHIRP / R-LINK integration status

The Oracle runtime currently exchanges signed JSON bundles over the transport-neutral HTTP adapter and local two-node test harness. The RP13E / CHIRP adapter contract is documented, but the current CHIRP control codec still lacks a versioned, bounded application-payload carrier for assertion bundles. No existing CHIRP control kind is overloaded. Live CHIRP synchronization remains blocked until the RP13E carrier contract and cross-repository conformance tests exist.

## Not production-ready

This is an implementation foundation, not a production federation deployment. Production key custody/HSM, independent interoperability testing, automated key rotation, signed peer-identity and authority-grant revocation/tombstone propagation across multiple peers, durable cursor pagination, conflict adjudication workflow, rate limiting, continuous sync scheduling, consensus, backup/restore drills, and production TLS operations remain follow-up gates. No live peer sync or production deployment is claimed.

Project repositories remain authoritative for their own code; protocol repositories remain authoritative for their wire specifications. Oracle coordinates cross-project records without becoming a required runtime dependency for local Venice network services.

Never commit secrets or sensitive credentials.
