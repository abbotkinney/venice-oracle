# VENICE PROJECT — MASTER CONTEXT FOR AI CLIENTS
Version 0.1.2 · 2026-12-12 · Active handoff
Supersedes version 0.1.1 dated 2026-12-09.

## Mission
Build a local-first community communications and creative ecosystem around Venice Beach:
Venice Tag for community identity/discovery and local music; Venice Bridge for local network
infrastructure and services; Venice Voice for audio calling; FTW Ring for the FTW application
and owner-facing tools; Venice Oracle for shared, versioned project information and coordination.

The system must not depend on one AI provider. Multiple AI clients and coding agents must share
the same project facts, decisions, schemas, maps, and status.

## Names and boundaries
- **Venice Oracle:** shared source of truth, provenance, change history, project registry, network
  inventory, and machine-readable exports/API.
- **Venice Bridge:** network/service infrastructure and local gateway. Local functions should
  continue if the VPS or internet is unavailable.
- **Venice Tag:** community-facing experience, local music and connecting people; not merely a
  generic internet portal.
- **Venice Voice:** audio calling layer; target architecture discussed is WebRTC/LiveKit with
  P2P-first media and TURN fallback. Do not assume deployed.
- **FTW Ring:** existing FTW project/application and intended home for an owner-facing Oracle/map
  viewer. Preserve existing camera/security functionality; do not conflate the Ring app with
  Venice Tag or rewrite it casually.
- **AREDN adapter:** a Venice Bridge integration that reads authorized AREDN node/service/link
  information. AREDN itself owns RF and mesh routing.
- **SignalMatrix:** candidate Linux operations dashboard/multi-network integration.
- **Crow:** candidate AREDN-native messaging application and radio-network bridge.

## Current architecture direction
1. Local-first: Venice.local and local Bridge services remain useful without Oracle/VPS connectivity.
2. Oracle provides central coordination, canonical records, identity/registry services, history,
   and cross-client context; it is not the sole runtime dependency for local communications.
3. Local gateways cache configuration and queue permitted telemetry for later synchronization.
4. AREDN, Wi-Fi/Ethernet, Meshtastic, MeshCore, and internet/VPN are distinct transports. Do not
   collapse their security/regulatory boundaries.
5. Applications (Crow, SignalMatrix, Venice Voice, Icecast, etc.) sit above transports.
6. FTW Ring should present the map and system status; canonical data should live in the Oracle
   record store, not in UI code or an agent's memory.

## Known work and honest status
- Oracle Portal 0.2: a generated FastAPI/SQLite/Docker starter exists. It currently handles Bridge
  enrollment, heartbeat, status, and guest portal sessions. It is NOT a general project knowledge
  base and has no network map API. Not deployed.
- Spectrum Manager SM-1/SM-2: a generated Rust/Axum starter exists for radio inventory and
  heartbeat APIs, with an FTW Viewer dashboard component. The initial registry is in-memory.
  Package not merged into the private repo or deployed.
- Spectrum Manager SM-3: a separate generated reference package proposes SQLite persistence,
  heartbeat history, audit, backup/restore. Not merged or tested against the actual repo.
- BATMAN-adv integration: a generated reference package exists. It is not an AREDN adapter.
- AREDN Adapter: specification work exists in conversation; no completed adapter code is
  established by this handoff.
- FTW Ring Viewer: a PDF design/implementation note describes an owner console for FTW camera
  events backed by Cloudflare Worker/D1/R2. Do not replace this app or its backend. Oracle map
  integration should be a separate feature/module.
- No completed, live, shared Oracle knowledge base or Oracle-backed editable map has been
  established. The map in this package is a local editable prototype.

## Network facts supplied by the project owner (not live-verified)
These are reported inventory entries, not proof of current reachability, RF adjacency, or route.
See `map/data/network.geojson` for coordinates and provenance.
- Culver City ARES: MikroTik hAP ac3; reported 34.009603, -118.415558; AREDN-10-v3;
  reported 2397 MHz, 10 MHz bandwidth, 3 dBi omnidirectional antenna, uptime six days at
  time of report.
- AJ7C-LBE5acGen2-MarycrestToGreaterLA_VA: reported 33.99972, -118.38358; 23 dBi 15-degree
  dish; azimuth 310 degrees; AREDN-10-v3; channel 179; 5890–5900 MHz; 10 MHz.
- An AREDN node with name not retained in this handoff: reported 33.835, -118.368.
- PBX 54147 Meshphone: reported 43.956136, -124.075042; MikroTik hAP ac lite; firmware
  4.26.10.0; API 2.0.
- Aux Tunnel Server: reported 43.98638, -124.09308; MikroTik hAP ac lite; user reported it
  connects 10+ nodes. This is not proof of its exact topology or live state.
- AJ7C-Backbone was described as linking-backbone-only; no coordinates included here.

## Important constraints
- Do not deploy, change DNS, open firewall ports, modify VPNs, or alter live radio/router settings
  without explicit authorization.
- Do not claim any code was merged, built, tested, or deployed unless the actual operation occurred.
- Keep local Venice networking functional if Oracle is unavailable.
- No secret keys, passwords, enrollment tokens, bearer tokens, private user data, or personal
  identifiers in the Oracle knowledge records or AI context files.
- AREDN is amateur-radio infrastructure. Do not route encrypted/obscured content over amateur
  RF in violation of applicable rules. Keep private Venice Voice/identity traffic off AREDN RF.
- Crow's bridge behavior can terminate encryption at the bridge and expose forwarded content on
  AREDN. Treat cross-network forwarding as an explicit policy decision, never a default.
- Do not infer direct RF links from a node appearing on a map or mesh host list.
- AREDN owns routing; Venice Bridge adapter should initially be read-only.

## How every AI client should work
1. Read this file first, then `docs/DECISIONS.md`, `docs/ARCHITECTURE_AND_STATUS.md`, and the
   relevant module specification.
2. Treat records marked `reported` as owner-supplied, not independently verified.
3. Before implementation, inspect the actual repository, current branch, existing pull requests,
   and applicable specifications. Never assume a generated ZIP is merged.
4. When a task is authorized, prefer a complete implementation over a proposal unless the task
   itself is to produce a proposal or design document.
5. Implement on an isolated feature branch; add or update tests; run relevant checks; fix failures
   within scope; commit; open or update a pull request; and respond to review feedback.
6. List exact files changed and report completed, tested, proposed, blocked, and not-deployed work
   separately. A plan, branch, or draft PR alone is not a completed implementation.
7. Update the Oracle change log and record provenance when new canonical facts or decisions are
   accepted. Canonical Oracle record changes follow `SYSTEM_OF_RECORD.md`.
8. If two sources conflict, preserve both observations and mark the conflict; do not silently
   choose one.
9. Never expose secrets in logs, commits, AI context exports, screenshots, or map popups.

## AI implementation and delivery rules
AI clients are expected to implement authorized tasks, not merely describe how someone else could
implement them. Once the project owner authorizes a task, an AI client may:

1. Inspect the repository, current branch, existing issues and applicable specifications.
2. Create or use an isolated feature branch.
3. Implement the requested code, documentation, and configuration changes.
4. Add or update tests and run all available relevant checks.
5. Fix failures within the authorized scope.
6. Commit changes and open or update a pull request.
7. Respond to review comments and continue implementation.
8. Report exact commits, changed files, test results, and remaining limitations.

### Approval boundaries
- Authorization to implement a task permits work on an isolated branch; it does not by itself
  grant merge or deployment authority.
- **An AI client may merge a pull request when the project owner explicitly authorizes that exact
  pull request to be merged.** A general instruction to implement, finish, or clean up work is not
  merge authorization.
- Before an owner-authorized merge, the AI must inspect the current PR head, required checks,
  review state, mergeability, and changed files. Required checks and independent review remain
  required unless the owner explicitly authorizes a specific exception for that PR.
- Never merge a different PR, broaden the authorization to other branches, or treat one merge
  authorization as standing permission for future merges.
- Frozen protocol or compatibility changes require explicit authorization and compatibility
  evidence. Preserve existing compatibility requirements unless the owner authorizes a change.
- Canonical Oracle record changes must follow `SYSTEM_OF_RECORD.md`; this data-approval rule does
  not prohibit ordinary code implementation.
- Deployment, DNS, firewall, VPN, and live hardware/radio changes require explicit authorization.

### Completion standard
Report each state separately:
- Implemented
- Tests passed
- Tests failed or not run
- Pull request opened or updated
- Independent review completed
- Merged
- Deployed

Do not imply that one state proves another. In particular, an open PR is not a merge, and a merge
is not a deployment.

## Current shared priorities
Priorities are maintained in the current roadmap, decision log, and active task instructions.
The priorities listed elsewhere in this handoff are a dated snapshot, not permanent restrictions
or a reason to defer a newer owner-authorized task. Before starting work, reconcile this snapshot
with the current repository and current owner instructions.
