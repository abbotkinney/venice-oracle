# Oracle system flow — wireframe v0.1

**Status:** PROPOSED — architecture sketch, not an implemented runtime.

```mermaid
flowchart TD
  A[Local projects, nodes, agents, MCP resources] --> B[Discovery and intake]
  B --> C[Identity and provenance checks]
  C --> D[Capability interview / safe tests]
  D --> E[Evidence and assertion store]
  E --> F[Typed relationship graph / bounded indexes]
  F --> G[Policy and authority evaluation]
  G --> H{Decision}
  H -->|Permit with explicit coverage| I[Scoped capability / local enforcement]
  H -->|Deny| J[Record denial]
  H -->|Warn / conflict / unknown| K[Defer and escalate]
  I --> L[Execution receipt and outcome]
  J --> M[Append-only audit history]
  K --> M
  L --> M
  M --> N[Review, correction, calibration, repair]
  N --> E
  E <--> O[Federated peer exchange]
```

## Plane separation

- **Fast/local plane:** protocol frames, resource handles, discovery, caches, bounded local reads. It must continue without Oracle.
- **Governance plane:** identity lineage, role/delegation, policy, evidence, approval, revocation and audit.
- **Federation plane:** exchange signed/versioned records and negotiated policy references; no universal root authority.
- **Repair plane:** detect → classify → plan → authorize → execute → verify → receipt → rollback/escalate.

## Data authority

Project code and protocol repositories remain authoritative for their own artifacts. Oracle stores references, evidence, decisions and projections; it does not silently rewrite upstream truth. Corrections append a superseding record and preserve the prior assertion.
