# Authority Registry

**Version:** 0.1  
**Status:** PROPOSED — requires owner ratification  
**Purpose:** Record who or what may perform which actions, over which resources, under what evidence and expiry conditions.

## Core rule

Identity is not authority. A platform account, agent name, MCP endpoint, successful test, reputation score, or model response does not grant permission. Authority is an explicit, scoped, revocable record issued by an authorized principal and checked at execution time.

The registry records authority; it does not create authority merely by listing a principal.

## Authority record fields

Each authority grant should include:

- Stable `authority_id` and schema version.
- Principal identifier and principal type (human, organization, service, agent, platform account).
- Issuer and evidence that the issuer may delegate this authority.
- Resource scope: exact repository, service, namespace, project, or resource IDs.
- Allowed actions and explicitly denied actions.
- Conditions: approval requirements, environment, rate/resource limits, data classification, and network boundaries.
- Valid-from and expiry timestamps.
- Revocation status and revocation evidence.
- Delegation rules; no onward delegation unless explicitly allowed.
- Authentication method and credential/key reference (never the secret itself).
- Last verification timestamp and source evidence.

## Bootstrap observations (not ecosystem-wide grants)

| Principal / role | Observed basis | Scope that is evidenced | Not established |
|---|---|---|---|
| `github:abbotkinney` | GitHub collaborator permission lookup returned `admin` on 2026-12-09 | Repository administration for `abbotkinney/venice-oracle` | Authority over other repositories, services, Venice Bridge nodes, people, or third-party systems |
| Repository owner: AbbotKinney | Explicit owner direction in this project conversation and D-0004/D-0005 | Owner decisions for this Oracle repository, as recorded | Any broader organizational delegation not recorded in source policy |

These are evidence-backed observations with a limited scope, not cryptographic identity verification or proof of the human physically operating a client.

## Initial roles to implement

### 1. Registry Steward — first Oracle role

**Initial capability profile: read-only discovery + draft evidence creation.**

Allowed:
- Read explicitly registered project/resource metadata.
- Discover MCP/API endpoints only through approved sources and within configured network boundaries.
- Perform safe health checks and metadata inspection.
- Run capability interviews only against synthetic fixtures or endpoints explicitly allowlisted for testing.
- Record observed capabilities, limitations, timestamps, and evidence as draft/proposed records in Oracle's own store.
- Recommend task/resource matches with uncertainty and provenance.

Denied:
- Change canonical project records or policies.
- Grant, expand, or delegate authority.
- Read secrets, private user data, or arbitrary filesystem/network locations.
- Invoke write-capable MCP tools or mutate external systems.
- Merge PRs, change repository settings, create credentials, deploy, alter DNS/firewalls, or revoke other principals.
- Convert its own test result into approval or trusted status.

The Registry Steward role is a proposed design target. No autonomous service principal or runtime capability has been created or granted by this document.

### 2. Evidence Recorder

May append observations and execution receipts to Oracle's own evidence store, subject to schema validation and source attribution. Cannot alter prior records or promote draft evidence to independently verified status.

### 3. Independent Reviewer

May inspect a defined change set and submit a formal review. Must be distinct from the PR author and the actor whose work is under review. A review is scoped to an exact commit SHA; a changed head requires review of the new head.

### 4. Owner / Delegated Approver

May approve specified governance decisions within an explicit scope. Owner authority does not silently transfer to agents. Delegates require recorded scope, duration, and revocation conditions.

## Authorization check

Before an action, the executor must verify all of the following:

1. Authenticated principal matches the grant.
2. Grant is active, unexpired, and not revoked.
3. Target resource is inside the grant's exact scope.
4. Requested action is explicitly allowed and not denied.
5. Required decision, independent review, or human confirmation exists.
6. Policy and authority versions are current.
7. Capability evidence is valid for this task and environment.
8. The operation is within resource, rate, data, and network limits.

If any check is missing, stale, contradictory, or unavailable, return `defer` or `deny`; never default to allow.

## Revocation and delegation

Revocation takes effect at the enforcement point as soon as the revocation record is observed; offline nodes must use a bounded revocation freshness window and fail closed for consequential writes when that window expires. Delegation is disabled by default. A grant cannot be broader or longer-lived than the issuer's own authority.

## Bootstrap implementation boundary

The first runtime should expose only:
- `list_resources` and `get_resource` for registered metadata;
- `probe_health` for explicitly registered endpoints;
- `run_capability_fixture` for synthetic, local test fixtures;
- `append_draft_observation` to Oracle's own draft/evidence store.

No external write tools are connected in the first release. No generic shell, arbitrary URL fetch, filesystem traversal, repository mutation, deployment, or credential-management capability is included.
