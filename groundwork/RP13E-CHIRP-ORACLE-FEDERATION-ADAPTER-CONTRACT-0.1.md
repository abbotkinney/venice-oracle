# RP13E / CHIRP ↔ Venice Oracle Federation Adapter Contract 0.1

**Status:** CONTRACT DEFINED; ADAPTER BLOCKED ON A VERSIONED R-LINK APPLICATION-PAYLOAD CARRIER.  
**Ownership:** Venice Oracle owns federation semantics and records. RP13E owns CHIRP/R-LINK wire codecs and transport adapters.

## 1. Purpose

Carry Oracle's already-authenticated federation protocol over RP13E/R-LINK without moving peer membership, namespace agreements, provenance, revocation authority, or federation truth into RP13E.

The Oracle federation runtime remains transport-neutral. Its canonical messages are the signed objects produced by `FederationNode`:
- `challenge`;
- `challenge_ack`;
- `assertion_bundle`.

The signature covers the complete canonical Oracle message. The RP13E adapter transports the exact signed bytes and must not rewrite, normalize, re-serialize, or selectively strip signed fields.

## 2. Existing CHIRP compatibility and gap

The current RP13E PR #23 CHIRP v2 control record defines kinds 1–7:
1. advertise;
2. handshake request;
3. handshake response;
4. descriptor query;
5. descriptor reply;
6. rights notice;
7. standing notice.

The current CHIRP v2 codec is explicitly a control-record codec. It does not encode an Oracle assertion bundle or a generic application-data body. The existing identity descriptor (DSC2), reverse reference (RREF), adapter profile (APF1), and evidence (EVD1) formats are separate records and do not supply that missing application payload.

**Do not overload rights notice, standing notice, descriptor reply, or any other existing kind as an assertion bundle.** The Oracle adapter cannot be called complete until RP13E defines a versioned, length-bounded application-payload carriage mechanism and a CHIRP message kind/profile for federation sync.

## 3. Required transport mapping

Once RP13E provides that carrier, the adapter must map:

| Oracle signed message | CHIRP control semantic | Payload |
|---|---|---|
| `challenge` | handshake request | Exact canonical signed Oracle challenge bytes |
| `challenge_ack` | handshake response | Exact canonical signed Oracle acknowledgement bytes |
| `assertion_bundle` | New versioned federation-sync / application-data kind | Exact canonical signed Oracle bundle bytes |

CHIRP control fields must bind to the same authenticated transport session:
- context ID ↔ stable federation exchange/context identifier;
- sender and target node IDs ↔ provisioned RP13E node identifiers mapped to Oracle peer IDs by local operator configuration;
- nonce ↔ Oracle challenge nonce, with an explicit 16-byte derivation/encoding rule;
- issued/expiry time ↔ a documented clock profile, never an undocumented mixture of wall and monotonic clocks;
- descriptor references ↔ opaque DSC2 descriptor IDs only when the descriptor is actually available and verified.

The adapter must document deterministic ID mapping and reject missing, ambiguous, or conflicting mappings. A node ID in a CHIRP header is not itself an Oracle peer identity.

## 4. Authentication and authority

- Oracle Ed25519 signatures remain authoritative for Oracle federation messages and are verified by Oracle against locally pinned peer keys.
- RP13E transport/session authentication is an additional channel binding, not a replacement for Oracle signature verification.
- The adapter must bind the exact payload bytes to the authenticated R-LINK session and to the CHIRP sender/target/context/nonce fields.
- A parsed CHIRP descriptor, RREF, rights notice, standing notice, path, contact window, adapter profile, or successful delivery receipt is evidence/data only. None creates an Oracle trust pin, namespace grant, Phonecian lease, execution permission, relay right, or radio transmit authority.
- Phonecian Supervisor remains the sole lease issuer. Oracle federation membership never grants a Phonecian lease.
- Oscar outcomes remain `OK`, `DEFER`, or `REFUSE`; no CHIRP message may convert an `OK` into a grant or capability.

## 5. Bounds and failure behavior

The RP13E adapter must:
- enforce the negotiated APF1 application payload ceiling before sending;
- use explicit fragmentation/reassembly only when the selected adapter profile supports it;
- enforce a hard maximum reassembled Oracle payload size no greater than Oracle's configured HTTP/body limit;
- reject truncated, duplicate, out-of-order, expired, wrong-context, wrong-recipient, or wrong-session fragments;
- avoid allocating based solely on an untrusted advertised length;
- reject unsupported protocol/schema versions and downgrade attempts;
- pass the reconstructed bytes unchanged to Oracle's signature/schema/replay validation;
- report transport delivery separately from Oracle acceptance and separately from application authorization.

Transport retry must not mint a new Oracle identity or mutate assertion content. Oracle's nonce/replay store remains the final replay guard.

## 6. Conformance tests required before adapter release

1. Cross-language golden vectors for the new CHIRP federation-sync kind and payload framing.
2. Challenge and acknowledgement mapping with exact byte preservation.
3. Signed bundle round-trip over a real RP13E transport adapter.
4. Wrong sender, target, context, nonce, session binding, and descriptor mapping all deny.
5. Payload size, fragment count, reassembly memory, timeout, duplicate fragment, and truncation limits.
6. Unsupported version and downgrade rejection.
7. Oracle rejects altered payload bytes even if the CHIRP control record parses.
8. Transport ACK without Oracle signature acceptance is not counted as successful federation sync.
9. Replayed Oracle nonce remains rejected after node restart.
10. Namespace publication and lifecycle revocation are enforced by Oracle's local persisted peer agreement.
11. No test path enables radio transmit, public enrollment, or Phonecian lease issuance.

## 7. Implementation ownership and sequencing

- **Venice Oracle PR #10:** owns this contract and the transport-neutral federation runtime. It must not import RP13E implementation code or duplicate CHIRP codecs.
- **RP13E PR #23:** owns the CHIRP application-payload extension, binary codec, cross-language vectors, and R-LINK transport binding. The required kind/profile must be added there under a new explicit schema version or compatible extension.
- **Integration follow-up:** a small adapter package may live in Oracle or a dedicated integration repository after the RP13E carrier is stable. It calls Oracle's transport-neutral challenge/receive APIs and the RP13E codec/transport through an explicit interface.
- **Release posture:** adapter remains disabled until both PRs pass software tests, a two-process network integration test passes, and independent security review approves the payload/session binding.

## 8. Current result

Oracle's signed JSON federation runtime and two-node HTTP transport tests exist. RP13E PR #23 has the CHIRP control, descriptor, reverse-reference, adapter-profile, and evidence codecs. The missing generic application-payload/federation-sync carrier is an explicit integration blocker, not an implementation that should be guessed or silently simulated.
