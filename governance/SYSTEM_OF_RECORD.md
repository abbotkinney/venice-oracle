# Venice Oracle — System of Record Rules

Version 0.1.1 · 2026-12-09 · Active policy
Supersedes the version dated 2026-12-06.

## 1. Canonical ownership
The canonical project records should be stored in a version-controlled repository and later
served by the Oracle API/database. The FTW Ring map is a view, not the master copy. AI chats,
screenshots, exported PDFs, and dashboard caches are not authoritative records.

Recommended repository root:
`venice-bridge/oracle/`

Suggested layout:
```text
oracle/
  README.md
  context/MASTER_CONTEXT.md
  records/
    projects/
    decisions/
    network/
    services/
    equipment/
    observations/
  map/network.geojson
  schemas/record.schema.json
  changelog/CHANGELOG.md
  exports/ai-context/
```

## 2. Record envelope
Every record should include:
- `id`: stable UUID or stable slug.
- `type`: project, node, link, service, equipment, decision, observation, issue, document.
- `title`: human-readable label.
- `status`: proposed, reported, observed, verified, stale, retired, rejected.
- `source`: who/what supplied the fact (owner, adapter, vendor docs, test run, AI proposal).
- `observed_at`: timestamp of observation, if applicable.
- `verified_at`: timestamp of independent verification, if applicable.
- `confidence`: low, medium, high, or not_assessed.
- `owner`: responsible project/operator role, not personal credentials.
- `tags`: searchable labels.
- `data`: type-specific content.
- `updated_at`: record revision time.

## 3. Provenance/status rules
- `reported`: supplied by the project owner or another identified source.
- `observed`: directly collected by an adapter or test, but not independently validated.
- `verified`: independently checked by an identified procedure/person.
- `proposed`: design or recommendation, not implemented.
- `stale`: was once current but is beyond its freshness window.
- `retired`: intentionally no longer active.
- `rejected`: considered and explicitly declined.

Every map pin must retain `source`, `observed_at`, `status`, and a note. Coordinates are not proof of connectivity.

## 4. Updates from AI clients

These rules govern canonical Oracle records, not ordinary software development. AI clients may
implement software changes on authorized feature branches, including code that reads, validates,
exports, or updates Oracle records. A human approval requirement for canonical data must not be
interpreted as a prohibition on implementing code.

For canonical record changes:
1. Read the current canonical record.
2. Prepare a patch with changed fields only.
3. Include reason, source, timestamp, and confidence.
4. Submit the patch for the required owner approval.
5. Apply the approved change with revision checking.
6. Append a changelog event and regenerate dependent exports/map views.

AI clients must not silently overwrite canonical records or resolve conflicting observations by
choosing one without an authorized decision. Code implementation and canonical record approval
are separate workflows. Independent review or owner approval requirements for data and protected
changes do not prevent an AI client from preparing a complete implementation for that review.

A future API should use authenticated, scoped write access and optimistic concurrency (`revision` or
`If-Match`) to prevent two agents overwriting each other.

## 5. Conflict handling
Do not delete conflicting observations. Store each observation separately with source and time.
The canonical summary can say `conflicted` and link to both observations until resolved.

## 6. Security and data minimization
Never store passwords, private keys, bearer tokens, invite codes, personal secrets, or private
calling/message content. Avoid publishing precise locations of private infrastructure unless the
owner explicitly approves the visibility scope. Support visibility classes:
- `public`
- `community`
- `operator`
- `private`

## 7. API proposal (not implemented by Portal 0.2)
Suggested future routes:
- `GET /api/oracle/v1/health`
- `GET /api/oracle/v1/records?type=node&tag=aredn`
- `GET /api/oracle/v1/records/{id}`
- `POST /api/oracle/v1/records` (scoped writer)
- `PATCH /api/oracle/v1/records/{id}` (revision-checked)
- `POST /api/oracle/v1/observations`
- `GET /api/oracle/v1/map/network.geojson`
- `PUT /api/oracle/v1/map/network.geojson` (owner/editor only; revision-checked)
- `GET /api/oracle/v1/changes?since=...`
- `GET /api/oracle/v1/exports/ai-context`

These routes are a proposed contract only. Do not assume they exist in the current FastAPI starter.

## 8. Sync model
- Oracle VPS: canonical shared record service when reachable.
- Local Bridge: read cache + permitted write queue, with local operation continuing offline.
- FTW Ring: authenticated read/update interface; never embed admin token in browser JS.
- AI clients: read exported context or call scoped APIs; canonical record writes follow section 4
  and require approval/audit. Software implementation follows the project handoff and repository
  governance rules.
- Sync: idempotent event IDs, revision checks, UTC timestamps, conflict queue.
