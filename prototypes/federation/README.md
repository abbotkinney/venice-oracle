# Venice Oracle federation runtime — 0.1 prototype

This prototype implements a transport-neutral, two-way federation exchange over
the canonical Oracle assertion store. It uses Ed25519 peer keys, signed peer
descriptors, 60-second challenge/response handshakes (1,024 global pending, 8 inbound per peer, 4 outbound per peer), signed transport bundles and
per-assertion origin signatures. It persists local identity pins, bilateral
federation agreements, membership, scoped authority grants, sync receipts,
conflicts, and revocation history in the same SQLite database.

## Install and test

Python 3.12 is used by CI. Install the runtime dependencies and run tests
from the repository root:

```sh
python -m pip install -r requirements-federation.txt
python -m unittest discover -s prototypes/federation -p 'test_*.py' -v
```

## Trust configuration

Each node is provisioned out-of-band with:
- its own Ed25519 private key and key ID;
- its stable peer ID and namespaces it owns;
- each remote peer's pinned Ed25519 public key and key ID;
- the exact namespaces that peer may publish to this node;
- the subset of those namespaces where the peer may propagate lifecycle revocation.

A descriptor is self-signed, but self-signature alone does not establish trust.
The receiver compares its key ID and public key with its local pin. Unknown,
revoked, stale, or key-mismatched peers are rejected. Key rotation requires an
out-of-band pin update; there is no trust-on-first-use behavior.

## Exchange flow

1. Initiator creates a signed challenge containing a fresh random nonce,
   receiver binding, timestamp, protocol version, and signed descriptor.
2. Receiver verifies the pinned identity, signature, timestamp, version, and
   receiver binding; it records the nonce and returns a signed acknowledgement.
3. Initiator verifies the acknowledgement and its nonce/peer binding.
4. Initiator sends a signed, bounded assertion bundle bound to that nonce.
5. Receiver validates the federation-message JSON Schema, sender signature,
   freshness, one-time nonce, recipient, content digest, each origin-node
   signature, persisted authority grant, and local namespace allowlist.
6. The reverse direction repeats with a separate nonce.

The WSGI adapter exposes:
- `GET /healthz`
- `GET /v1/federation/descriptor`
- `POST /v1/federation/challenge`
- `POST /v1/federation/sync`

The federation HTTP adapter requires HTTPS for non-loopback requests. Put it behind a
proper TLS reverse proxy and add network rate limits / request logging before
any public deployment. Signed messages authenticate pinned peers; they do
not protect availability against denial-of-service traffic.

For local operator visibility, run the separate read-only dashboard service:

```sh
python -m prototypes.federation.status --db ./venice-oracle.sqlite --port 8766
```

Open http://127.0.0.1:8766/. It binds only to loopback and opens the database
read-only; it has no enrollment, authority, or mutation endpoints.

## Scope and conflict rules

- The assertion store remains the only canonical record store. The SRR facade
  in `prototypes/srr/compat.py` maps the previous Kernel-facing triple API
  into Oracle assertion envelopes; it does not create another SQLite schema.
- Namespace publication and lifecycle revocation are distinct persisted grants. SRR reads use `assertion.read`; SRR writes require both reporter `assertion.append` authority and the local node signer; the node's own append grant is recorded in the governance event.
- Assertion append, federation export/import, peer revocation, and lifecycle revocation are checked against exact, active, unexpired authority records. Before a terminal lifecycle record can be exported, Oracle requires a matching schema-validated governance receipt and verifies that its retained grant was valid at the event time. A direct low-level lifecycle write without that receipt fails closed. Grant and revocation transitions are written as schema-validated governance events.
- Local peer identity and each bilateral peer agreement/membership are pinned in SQLite. A changed local or remote key/scope fails closed; key rotation requires a separately reviewed workflow.
- A remote peer's identity does not grant execution, resource access, policy
  authority, radio transmit, or Phonecian Supervisor leases.
- Imported assertions remain claims with their original provenance. The bundle
  signature authenticates the transfer peer; the separate origin-node
  signature preserves the original Oracle node attribution across relays.
  Neither signature proves the truth of the assertion or the reporter's authority.
- Identical assertion ID + identical content digest is idempotent.
- Same assertion ID + different digest is recorded as a conflict; local data
  is not overwritten. Resolution is explicit/manual, not last-write-wins.
- Assertion `revoked` state is applied only when the receiver's local namespace
  configuration and `federation.lifecycle.revoke` grant both allow it. Other
  terminal lifecycle kinds are not yet federated. Terminal local states cannot
  be reopened.
- Peer synchronization freshness is reported separately. A stale/offline peer
  means newer revocations may be unknown; it must not be treated as current.
- Batches are bounded to 100 records. Oversized batches fail explicitly; this
  prototype does not yet paginate large namespaces.

## Important limitations

Prototype only: no production key custody, hardware-backed signing, automated
key rotation, global trust roots, quorum/consensus, distributed transaction,
conflict adjudication workflow, large-scale pagination, continuous background
sync, rate limiting, or production deployment. Federation export currently
fails closed if a namespace exceeds the bounded batch; durable cursor pagination
is still required. The local two-node harness
exercises the same signed protocol steps but is not a substitute for an
independent network interoperability test.

Never use an imported assertion as a capability or authorization decision.
Phonecian Supervisor remains the sole lease issuer. Oracle records and
federates claims; resource owners and execution services retain their own
authority.


## Durable local peer registry

The runtime persists each operator-pinned peer key, key ID, namespace publication
scope, lifecycle-revocation scope, and current revocation state in the same
Oracle SQLite database. Pin and revocation events are append-only. Constructor
configuration may seed a new pin, but it cannot silently replace an existing
key or alter an existing scope agreement. A persisted revocation is sticky
across restart and cannot be cleared by supplying `revoked: false`. Key
rotation, grant changes, and trust restoration are intentionally not exposed
as automatic runtime operations; they require a separately reviewed operator
workflow.


## Local status dashboard

Run the separate read-only status server from the repository root:

```sh
python -m prototypes.federation.status --db ./venice-oracle.sqlite --port 8766
```

Open http://127.0.0.1:8766/. The server binds to loopback only and opens the
SQLite database in read-only mode. It reports the local identity pin, peer
pins, bilateral agreements, memberships, grant scopes/expiry, inbound sync
freshness, preserved conflicts, and recent governance events. It has no
enrollment or mutation routes.

## Current runtime boundary

The federation WSGI app and HTTP client are embeddable components; this branch
does not yet provide a production service launcher or key-management daemon.
The local dashboard has its own loopback launcher. Live network deployment
requires an operator-managed Ed25519 key, secure WSGI hosting/TLS, rate limits,
backup/restore procedures, and independent interoperability review.
