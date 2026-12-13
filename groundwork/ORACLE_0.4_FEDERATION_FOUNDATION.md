# Oracle 0.4 — Federation Foundation

**Status:** PROTOTYPE IMPLEMENTED ON FEATURE BRANCH; NOT RATIFIED, NOT PRODUCTION.

## Decision

Venice Oracle is the system of record for cross-project federation identity,
peer relationships, namespaces, provenance, rights agreements, revocation
history, and synchronization status. RP13E/R-LINK remains a transport and
compact protocol provider. Kernel/L-Web consumes scoped Oracle read contracts
and performs resource/execution work under its own authority. Oracle is not a
required dependency for local network operation.

## Reconciliation of Oracle PR #2 and PR #6

PR #2's assertion-envelope SQLite store is the canonical persistence model:
it preserves the complete Oracle assertion envelope, namespace and graph,
typed RDF terms, reporter, authority, evidence, validity, verification,
integrity, and lifecycle history. It provides exact indexed forward/reverse
lookup and bounded traversal.

PR #6's SRR prototype contributes the Kernel-facing typed triple vocabulary,
reverse-lookup expectations, provenance shape, and bounded query interface.
Its independent `assertions` / `assertion_lifecycle` SQLite schema is not
carried forward as a second source of truth. The new
`prototypes/srr/compat.py` facade maps Kernel SRR assertions into the Oracle
envelope store and maps results back to the Kernel-compatible JSON shape.
The read API adds namespace-scoped, host-authorized SRR subject/object/
predicate queries. Thus there is one durable record model and one lifecycle
history, with a compatibility boundary rather than duplicate databases.

The canonical store now also has SQLite triggers preventing update/delete of
assertion records and lifecycle events. Terminal lifecycle states cannot be
reopened through the append API.

## Peer and federation model

Each Oracle node has a stable peer ID, a key ID, an Ed25519 key pair, and a
set of locally owned namespaces. Remote trust is configured out-of-band by
pinning peer ID, key ID, and public key. A self-signed descriptor is never
trusted merely because it is self-signed.

A bilateral federation agreement is represented by a durable pairwise
federation ID, local agreement record, and membership rows for both peers. Each
side persists its own local agreement decision. The runtime also pins the local
node identity/key and every remote peer ID, key ID, public key, namespace
publication scope, lifecycle-revocation scope and revocation state in Oracle's
SQLite database. Pin/revocation events are append-only.
A constructor configuration cannot silently replace a persisted key or scope;
a persisted revocation remains effective across restart. Key rotation, grant
changes and trust restoration require a separately reviewed operator workflow.

Each side independently configures what the other peer may publish to it. A
local grant is not a global or reciprocal grant. In addition, runtime actions
are checked against the persistent authority-grant registry: assertion append,
federation export/import, peer revocation, and lifecycle revocation each need
an exact principal/action/resource grant with an active validity interval. SRR reads use `assertion.read` grants; SRR writes check the reporter's `assertion.append` grant and the local node's signing grant. Low-level unsigned store inserts remain local-only and cannot be exported.
Grant creation and expiry/revocation produce governance events validated
against the shared event schema. Before a terminal assertion lifecycle event
is exported, the runtime requires a matching governance receipt and verifies
the retained grant was valid at the event time. Receivers apply only `revoked`
when both local namespace scope and a local `federation.lifecycle.revoke`
grant allow it; otherwise they preserve the assertion as a claim and ignore
the remote lifecycle state. The configured local owner principal is a
bootstrap trust boundary tied to local configuration and database access; it
is not cryptographic proof of the human operator.

The peer descriptor advertises identity, key, owned namespaces, and supported
protocol versions. The receiving node uses its local allowlist as authority;
a peer cannot grant itself namespace scope by changing its descriptor.

## Handshake and synchronization

The protocol uses schema-validated signed challenge/response with fresh random
nonces, peer and recipient binding, timestamps, and an explicit protocol
version. Challenges and acknowledgements expire after 60 seconds; pending admission is bounded to 1,024 global challenges, 8 inbound per peer, and 4 outbound per peer. Signed bundles are bound to a one-use handshake nonce and are rejected
on replay, staleness, key mismatch, recipient mismatch, unsupported version,
invalid content digest, missing/invalid origin signature, missing authority
grant, or unauthorized namespace. The transfer peer signature authenticates
the sender; the separate per-assertion origin signature preserves the original
Oracle node attribution when a bundle is relayed.

Synchronization is idempotent for identical assertion IDs and content
digests. A changed payload under an existing assertion ID is recorded as a
conflict and never overwrites local data. There is no last-write-wins merge.
The current prototype requires explicit/manual conflict adjudication.

Lifecycle propagation is separate from publication. Revocation/supersession
updates are applied only when the peer has explicit revocation scope for the
namespace. A terminal local lifecycle state cannot be reopened by a later
stale bundle. Peer synchronization freshness is observable; offline or stale
peers may not know recent revocations and must not be represented as current.

Federation agreements are bilateral and locally approved; the current prototype does not establish a global multi-peer membership consensus. Each node can independently suspend or revoke its local agreement.

## RP13E / CHIRP adapter boundary

See [RP13E–Oracle Federation Adapter Contract 0.1](RP13E-CHIRP-ORACLE-FEDERATION-ADAPTER-CONTRACT-0.1.md).
The current PR #23 CHIRP v2 control record does not yet define a generic
application-payload kind for Oracle's signed assertion bundle. Challenge and
acknowledgement semantics can align with CHIRP handshake request/response,
but the opaque signed Oracle JSON payload still needs a documented R-LINK
application-data carriage contract. The adapter is therefore specified but
not implemented; no CHIRP kind is overloaded to mean assertion bundle.

The federation runtime is transport-neutral and currently exchanges signed
JSON bundles. The operator index is available as a static page with a committed project-status JSON snapshot; when a local database exists, the same page can also use a separate
loopback-only, read-only runtime service (`python -m prototypes.federation.status`); it
reports persistent peer pins, pairwise agreements, memberships, grants, sync
freshness, conflicts, and governance events without exposing public keys or
mutation routes. The next transport adapter can frame the same canonical bundle
with RP13E CHIRP v2, but must not move peer membership, namespace grants, or
federation truth into RP13E. CHIRP path selection is transport feasibility,
not permission. An R-LINK observation is not a verified Oracle peer identity.
The current PR does not change RP13E or CHIRP wire formats.

## Acceptance evidence in this prototype

- two independent SQLite-backed Oracle stores exchange records in both
  directions;
- Ed25519 peer descriptors and challenge/response are verified against pinned
  public keys;
- unknown/mismatched peer keys and incompatible protocol versions are denied;
- namespace allowlists are enforced independently of the peer's own claims;
- replayed challenges/bundles and tampered signatures are rejected;
- identical records are idempotent; conflicting content is preserved and
  recorded for review;
- assertion `revoked` lifecycle state propagates only under receiver-local namespace scope and an active receiver-side grant, with a matching historical authority receipt;
- an interrupted/unsynchronized peer catches up on a later sync;
- peer freshness becomes stale after the configured freshness interval;
- Kernel SRR compatibility reads the same canonical store and cannot cross
  namespaces without a persisted, exact `assertion.read` grant.

CI results must be recorded against the exact tested commit. The current
workflow installs `cryptography` and `jsonschema`, runs store/authority/SRR/
federation/status tests, validates the federation and governance schemas, and
compiles Python sources. GitHub Actions runner allocation is currently failing
before job steps execute, so the expanded tests are not yet verified by CI. No
production network service, live key provisioning, or deployment is implied.

## Explicitly not implemented

No global identity authority, trust-on-first-use, signed peer-identity or authority-grant revocation/tombstone propagation across multiple peers, key rotation protocol,
hardware-backed key custody, distributed consensus, cross-peer transaction,
automatic conflict winner, large-batch pagination, continuous sync scheduler,
production TLS termination, DDoS controls, or capability issuance. Federation
membership and assertions never confer runtime privileges. Oracle remains
proposed until owner ratification and independent review.
