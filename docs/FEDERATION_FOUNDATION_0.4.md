# Venice Oracle Federation Foundation 0.4

**Status:** local implementation foundation; not a public service or production deployment.

## Ownership

Venice Oracle is the canonical owner of peer identities, federation membership, namespace-scoped authority grants, persistent assertions, reverse relationships, lifecycle events, and synchronization receipts. RP13E/R-LINK remains a transport and protocol provider. A CHIRP advertisement or transport node ID is not Oracle enrollment or authorization.

## Runtime foundation

- SQLite persistence with WAL and full synchronous commits.
- Pending, active, and revoked peer lifecycle; key changes are rejected until a reviewed key-rotation flow exists.
- Federation and per-peer membership records.
- Exact namespace-scoped, expiring, revocable authority grants.
- Typed IRI/literal assertion objects, provenance, deterministic content digests, and idempotent assertion IDs.
- Subject, predicate, and reverse-object indexes.
- Per-assertion Ed25519 origin signatures plus signed bundles; receivers verify both the sending peer and each assertion origin against locally approved active keys, along with namespace grants and content digests.
- Read-only status projection for the dashboard.

Private keys remain with the caller and are not stored by OracleStore. Public-key registration is pending by default. A local owner must approve a peer before signatures are accepted. No remote enrollment endpoint or key rotation is implemented.

## Authority boundary

A grant is narrow: one principal, action, and namespace. Missing, expired, revoked, mismatched, or out-of-scope grants deny. Grant creation and revocation require the configured local owner principal and JSON Schema validation. This is a local bootstrap boundary, not cryptographic proof of the human operator; operating-system access to the database and local configuration remains trusted. The runtime does not infer that an agent, platform account, or peer can issue grants. This foundation does not authorize arbitrary execution, repository mutation, deployment, radio control, or external writes.

## Replication semantics

A signed bundle is bound to sender, target, namespace, schema version, and records. Receivers verify the sender's active public key and bundle signature, the local inbound namespace grant, active federation membership, and each assertion origin signature and content digest before insertion. Replays are idempotent; same-ID/different-content collisions fail closed. This is a transport-agnostic signed-bundle API exercised against two local stores. It does not yet open network connections or include a live RP13E/R-LINK/CHIRP adapter. It does not implement consensus, automatic last-write-wins, signed tombstone exchange, or full cursor recovery.

## Status page

The static read-only dashboard is in dashboard/index.html. It is a view, not a second database. Live status requires a separately configured loopback-only local status API; the page must not be exposed publicly before that API is secured.

## Tests

Install requirements.txt and run python -m unittest discover -s tests -v. Authority grants are validated against the repository authority-grant JSON Schema before persistence.

Run the local read-only status page with:

    python -m pip install -r requirements.txt
    python -m venice_oracle.server --db ./venice-oracle.sqlite --local-peer-id peer:local --owner-principal-id owner:local

Then open http://127.0.0.1:8765/. The service binds only to loopback and exposes GET-only status and health routes. It is not a remote management API.

## Remaining release gates

- Validate runtime grants/events against the governance JSON Schemas and connect them to the event/decision/receipt contracts.
- Wire the bundle API to the reviewed RP13E/R-LINK/CHIRP transport contract; add signed revocation/tombstone exchange, per-peer namespace cursors, bounded delta pagination, and conflict inspection.
- If remote status access is ever required, add a separately reviewed authenticated TLS proxy; keep the current local status server loopback-only.
- Review key custody, backup/restore, schema migrations, and transport adapter integration.
- Keep public enrollment and production federation closed until those gates pass.
