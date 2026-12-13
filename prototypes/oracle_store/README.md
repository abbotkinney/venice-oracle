# Venice Oracle Assertion Store — 0.2 prototype

Local-first SQLite-backed registry for assertion envelopes. This is the first executable storage and reverse-lookup slice of the Oracle foundation.

## Implemented
- Stores the assertion envelope while preserving reporter, authority, evidence, validity, verification, and lifecycle separately.
- Supports typed RDF-style IRI and literal terms; equal lexical values of different types do not collide.
- Computes a SHA-256 digest over canonical JSON, excluding digest/signature slots.
- Enforces immutable assertion IDs: identical replay is idempotent; changed content is rejected.
- Maintains append-only lifecycle events; status changes do not rewrite the original envelope.
- Indexes namespace/graph + subject, object, and predicate.
- Provides exact forward lookup, reverse lookup (incoming edges), and bounded breadth-first traversal.
- Uses local SQLite; file-backed stores use WAL and FULL synchronous mode.

## Read-only WSGI API

The companion oracle_api.py module exposes GET /health, GET /v1/assertions/{assertion_id}, GET /v1/relationships/incoming, and Kernel SRR read routes. It is deliberately deny-by-default: the host must inject a trusted principal resolver and either a host namespace authorizer or the persistent OracleAuthorityRegistry. When the registry is supplied, exact `assertion.read` / `relationship.read` grants are checked against the same SQLite database. No request header is treated as identity. Writes are not exposed. The API is an embeddable WSGI application, not a deployed server.

## Limits
This assertion-store module is not itself a production SRR, distributed consensus service, full RDF 1.1 implementation, signature verifier, identity provider, or federation transport. The adjacent `authority.py` module adds persistent schema-validated grants and governance events over this same database; it is a local policy gate, not cryptographic proof of the human operator. The low-level store does not authenticate reporters or authority references. Recording means only that the local registry stored the submitted claim. No blank nodes, SPARQL, inference, entailment, global trust scoring, or implicit predicate-local-name matching.

Traversal is bounded by depth, result count, and work units. Callers must enforce access control and keep sensitive data out of assertion records.

## Run tests
From this directory:

~~~sh
python -m unittest -v
~~~

The assertion store itself uses the Python standard library. The authority registry additionally requires `jsonschema`; the federation runtime uses `cryptography`.

## Minimal use
~~~python
from store import OracleAssertionStore

with OracleAssertionStore("./oracle.sqlite3") as store:
    store.add_assertion(assertion_envelope)  # local-only; no origin signature
    incoming = store.reverse_lookup({"term_type": "iri", "value": "urn:venice:service:audio"})
~~~


## SQLite schema and migrations

The complete versioned schema is maintained in [schema.sql](schema.sql). It owns assertion, lifecycle, authority-grant and governance-event tables, indexes, and immutability triggers. The Python store applies this schema transactionally and records its version in SQLite `PRAGMA user_version`. Existing version-0 databases are upgraded additively; a database with a newer unsupported schema version is rejected rather than silently downgraded. Back up the database before any future migration that changes existing columns or data.
