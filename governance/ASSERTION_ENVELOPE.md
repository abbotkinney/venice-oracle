# Oracle Governance Contract: Assertion Envelope

**Document ID:** ORACLE-CONTRACT-ASSERTION-ENVELOPE  
**Version:** 0.1.0  
**Status:** PROPOSED — NOT RATIFIED  
**Owner:** Venice Oracle governance  
**Consumers:** L-Web SRR, Venice Bridge, Machine HR, Oscar-resolve, supervisors, applications  
**Compatibility:** Additive governance/data contract. Does not change RP-13, RP-13E, or any existing wire opcode.

## 1. Purpose

Define a portable, auditable record for a machine- or human-reported relationship assertion. The envelope preserves the semantic claim and the context needed to evaluate it without treating the claim as truth, permission, or a transport instruction.

A bare RDF triple is insufficient for the operational requirements of this ecosystem. The triple expresses *what relationship is claimed*. The envelope records who made the claim, where and when it applies, what evidence supports it, and what is known about its lifecycle.

The SRR stores and indexes assertions. Oracle governance defines authority and resolution rules. An assertion envelope does not itself grant authority.

## 2. Normative separation

Implementations MUST keep these concepts distinct:

1. **Assertion existence:** the record exists and can be retrieved.
2. **Verification state:** what evidence has been checked, by whom, using which method, and with what result.
3. **Authorization:** whether a requester may perform a specified operation under a governance decision.
4. **Usability:** whether this assertion is sufficiently current and applicable for a particular use.

No single `verified`, `trusted`, or `active` boolean may stand in for all four.

An authenticated transport packet proves only the applicable packet-authentication property. It does not prove that the assertion is true, that its reporter had authority to make it, or that a consumer may act on it.

## 3. Assertion envelope

The following JSON is the proposed logical shape. Fields marked REQUIRED are mandatory in a conforming record. Implementations may store fields in separate normalized tables, provided the exported record preserves their meaning.

```json
{
  "envelope_version": "oracle.assertion/0.1",
  "assertion_id": "urn:venice:assertion:01J...",
  "graph": {
    "namespace_id": "urn:venice:namespace:bridge01",
    "graph_id": "urn:venice:graph:services"
  },
  "triple": {
    "subject": {"term_type": "iri", "value": "https://venice.local/id/bridge01"},
    "predicate": {"term_type": "iri", "value": "https://venice.local/ontology#providesTransport"},
    "object": {"term_type": "iri", "value": "https://venice.local/id/audio-network"}
  },
  "scope": {
    "environment": "field-network",
    "resource_scope": ["urn:venice:namespace:bridge01"],
    "conditions": [],
    "audience": ["urn:venice:service:discovery"]
  },
  "reporter": {
    "principal_id": "urn:venice:agent:agent03",
    "principal_type": "agent",
    "key_reference": "did:example:agent03#key-1"
  },
  "authority": {
    "authority_ref": "urn:venice:authority:bridge01",
    "delegation_ref": null
  },
  "evidence": [
    {
      "evidence_id": "urn:venice:evidence:test-123",
      "evidence_type": "capability-test",
      "source": "urn:venice:test-run:123",
      "digest": "sha256:...",
      "observed_at": "2026-12-09T20:00:00Z",
      "summary": "Audio transport capability test completed",
      "result": "pass"
    }
  ],
  "validity": {
    "asserted_at": "2026-12-09T20:00:00Z",
    "valid_from": "2026-12-09T20:00:00Z",
    "valid_until": null
  },
  "semantics": {
    "ontology_refs": [
      {
        "term_iri": "https://venice.local/ontology#providesTransport",
        "source_ontology": "venice-local",
        "source_version": "0.1",
        "mapping_status": "local"
      }
    ],
    "schema_version": "venice-assertion-vocabulary/0.1"
  },
  "lifecycle": {
    "assertion_status": "recorded",
    "supersedes": [],
    "revokes": [],
    "conflict_group": null,
    "resolution_decision_ref": null
  },
  "verification": {
    "state": "unverified",
    "method": null,
    "verified_by": null,
    "verified_at": null,
    "verification_evidence_refs": []
  },
  "integrity": {
    "content_digest": "sha256:...",
    "signature": null
  }
}
```

This is an illustrative instance, not a claim that the identifiers, keys, tests, or signatures exist.

## 4. Field requirements

| Field | Requirement and meaning |
|---|---|
| `envelope_version` | REQUIRED. Version of this envelope contract. |
| `assertion_id` | REQUIRED. Stable, globally unique assertion-record identifier. Never reuse after revocation or deletion. |
| `graph.namespace_id` | REQUIRED. Authority/administrative namespace containing the assertion. |
| `graph.graph_id` | REQUIRED. Logical graph or collection within that namespace. |
| `triple.subject/predicate/object` | REQUIRED. Typed semantic terms. |
| `scope` | REQUIRED. Environment, resource scope, conditions, and intended audience. Empty conditions mean no additional condition is asserted, not universal applicability. |
| `reporter` | REQUIRED. Principal that submitted the assertion; it is not automatically the authority. |
| `authority` | REQUIRED. Authority context under which the assertion was accepted for recording. A null delegation means no delegation is claimed. |
| `evidence` | REQUIRED array; may be empty. References evidence without requiring large or sensitive payloads to be copied into the registry. |
| `validity` | REQUIRED. Assertion time and validity interval. |
| `semantics` | REQUIRED. Vocabulary/schema version and external mapping references. |
| `lifecycle` | REQUIRED. Append-only lifecycle references and current materialized status. |
| `verification` | REQUIRED. Separate verification state and method. |
| `integrity` | REQUIRED. Digest and optional signature metadata. |

### 4.1 RDF term profile

For Phase 1:
- Support IRI terms and literals with explicit datatype and language metadata.
- Blank-node identifiers are deferred unless a concrete use case requires them.
- A literal MUST NOT be silently treated as an IRI.
- Preserve the exact IRI string used by the source vocabulary.
- Unknown predicates may be stored as opaque IRIs; consumers MUST NOT infer semantics from the local name alone.

Proposed literal form:

```json
{"term_type":"literal","value":"available","datatype":"http://www.w3.org/2001/XMLSchema#string","language":null}
```

### 4.2 Scope

Scope prevents an assertion from being interpreted more broadly than intended. Scope may identify namespace, environment, device, software version, region, audience, or other typed constraints.

An assertion scoped to one Bridge, build, or network MUST NOT be generalized to all Bridges or all versions without a separate assertion or an explicit, authorized inference rule.

## 5. Lifecycle and status model

The current status is a materialized view of append-only lifecycle events. Do not erase the original assertion when it expires, is challenged, superseded, or revoked.

Suggested assertion statuses:
- `recorded`: accepted into the registry; truth not implied.
- `disputed`: a material conflict or challenge is recorded.
- `superseded`: a later assertion explicitly replaces it for a defined scope/time.
- `revoked`: an authorized revocation event invalidates it.
- `expired`: its validity interval ended.
- `rejected`: it was not accepted under the applicable recording policy.

Verification states are separate:
- `unverified`
- `checks_pending`
- `partially_verified`
- `verified_under_method`
- `failed_verification`
- `verification_stale`
- `challenged`

“Verified” MUST always be qualified by method, test/version, evaluator, scope, and time. It is not universal trust.

Usability is evaluated for a particular query/request and may return:
- `CURRENT`
- `STALE_USABLE`
- `STALE_BLOCKED`
- `CONFLICTED`
- `REVOKED`
- `EXPIRED`
- `UNKNOWN`

The query result MUST expose the reason and policy reference behind a usability decision. The assertion's stored lifecycle state must not be overwritten just because one requester is not authorized to use it.

## 6. Authority and recording

The reporter and the namespace authority are different roles unless explicitly proven to be the same principal.

The registry MUST preserve:
- reporter identity/reference;
- namespace authority reference;
- any delegation reference;
- the policy/version used to accept the record;
- whether the reporter was authorized to assert this predicate in this namespace and scope.

A registry may accept an untrusted report into a quarantined or reported state for investigation. Acceptance for storage MUST NOT be represented as authoritative acceptance.

Oracle defines who can issue, delegate, challenge, resolve, and revoke assertion classes. The SRR enforces the supplied policy context but is not the universal policy authority.

## 7. Evidence and provenance

Evidence records should be independently addressable and, where practical, content-addressed. Store digests and source references rather than duplicating large payloads or secrets.

Evidence metadata SHOULD include:
- evidence identifier and type;
- source/test-run/document reference;
- digest and digest algorithm;
- observation timestamp;
- evaluator/reporter;
- test case and version;
- result and limitations;
- data sensitivity classification;
- retention/availability reference.

Failed tests and negative evidence MUST be retained with provenance, subject to privacy, retention, and correction policies. Corrections append a new record; they do not silently rewrite history.

## 8. Web4 vocabulary mapping

The semantics registry SHOULD preserve external vocabulary identifiers and versioned source references. A mapping record must include:
- source term IRI and ontology/version;
- local term IRI, if mapped;
- mapping status: `exact`, `narrower`, `broader`, `related_not_equivalent`, `deprecated`, or `unresolved`;
- semantic rationale and examples;
- source/license reference where applicable;
- compatibility test references.

Similar names MUST NOT be assumed equivalent. An unresolved mapping remains unresolved. Changes to external vocabularies create a new mapping revision; they do not silently change old assertion meaning.

“Web4-compatible” is not a conformance claim. Interoperability is demonstrated only by passing published fixtures and mapping tests.

## 9. Serialization and integrity

For portable deterministic fixtures, the initial profile SHOULD use UTF-8 JSON with RFC 8785 JSON Canonicalization Scheme (JCS), subject to implementation review. Timestamps use RFC 3339 UTC form. Floating-point values SHOULD be avoided in identity, counters, and budget fields; use integers or decimal strings with declared units.

The content digest is calculated over the canonical assertion content with the integrity digest/signature fields excluded by a documented profile. The digest profile MUST identify its algorithm and canonicalization version.

Signatures are optional at the envelope layer and MUST identify the signing key reference and algorithm when present. Key ownership, revocation, delegation, and trust roots are governed separately. A signature proves control of a key over signed bytes, not the truth of the claim.

Phase 1 MUST include byte-stable fixtures for:
- insert and read;
- outgoing and incoming lookup;
- scoped assertions;
- unknown predicates;
- expiry and revocation;
- conflict preservation;
- canonical serialization and digest verification;
- export/import round trip.

## 10. Relationship to L-Web and RP-13

The semantic triple and its assertion ID are not L-Web resource handles and are not RP-13 fields.

A local resource reference remains scoped, for example:

`(namespace_id, table_id, generation, handle)`

A generation mismatch MUST return an explicit stale-handle result. It MUST NOT silently resolve to a different resource.

SRR implementations may use L-Web handles as local storage references, but exported assertions must retain stable semantic identifiers and must not expose a local handle as a globally meaningful identity.

No change to RP-13's 13-byte frame, RP-13E's experimental 19-byte envelope, or any opcode is authorized by this document. Compact assertion transport is a separate future proposal.

## 11. Privacy and retention

Relationship data may reveal topology, dependencies, identities, affiliations, and operational behavior. Each namespace must classify relationship data and define:
- public, restricted, private, or sensitive classes;
- read and assertion permissions;
- redaction/export rules;
- retention and deletion constraints;
- audit visibility;
- behavior for offline replicas and stale caches.

Do not place secrets, credentials, private keys, or unnecessary personal data in assertions or evidence references.

## 12. Phase 1 implementation boundary

Phase 1 is a local, single-process prototype:
- store assertion envelopes;
- validate required fields and term types;
- maintain subject/outgoing and object/incoming indexes;
- expose bounded lookup;
- track lifecycle and verification separately;
- rebuild derived indexes deterministically from authoritative assertion records;
- emit explicit stale/unknown/expired/conflicted/revoked states;
- generate canonical fixtures.

No full SPARQL, federation replication, economic ledger, automatic privilege grants, or compact transport encoding is included.

## 13. Acceptance criteria

A conforming Phase 1 prototype demonstrates:
1. Invalid or incomplete envelopes are rejected with field-specific errors.
2. Reporter, authority, evidence, verification, and lifecycle remain distinct.
3. Two contradictory assertions can coexist without silent overwrite.
4. Outgoing and incoming indexes return the same assertion IDs.
5. Index reconstruction from authoritative records is deterministic and tested.
6. Stale L-Web generations fail explicitly.
7. Expiry, revocation, supersession, dispute, and verification states are independently represented.
8. Unknown predicates are preserved without guessed semantics.
9. Canonical serialization fixtures are byte-stable across repeated runs.
10. No RP-13/RP-13E wire contract changes occur.

## 14. Status and change control

This document is a proposed governance/data contract, not an implemented API or wire protocol. Changes require a versioned proposal, compatibility notes, fixtures, and review by the relevant Oracle and L-Web maintainers. Ratification and implementation status must be recorded separately.
