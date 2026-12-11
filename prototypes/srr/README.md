# Kernel SRR compatibility facade

This package preserves the Kernel-facing typed triple and reverse-lookup
contract while using the single canonical `OracleAssertionStore` from
`prototypes/oracle_store`.

## Use

Run tests from the repository root:

```sh
python -m unittest discover -s prototypes/srr -p 'test_*.py' -v
```

`SrrAssertion` maps a typed subject-predicate-object assertion, namespace,
graph, and provenance into the Oracle assertion envelope. The facade does not
own a second database, lifecycle table, or independent identity model.

`SrrCompatibilityAdapter` exposes bounded subject, object, and predicate
queries. Every query requires a namespace and an active `assertion.read` grant
for its reader principal. Writes require an active `assertion.append` grant for
the reporter plus a node-bound signer; revocation requires an
`assertion.revoke` grant. Prefer `FederationNode.srr_adapter()` so the node
signs the envelope with its Ed25519 origin identity. A facade without a
persistent authority registry or signer fails closed for writes/reads.

The read-only WSGI API exposes Kernel-compatible `/v1/srr/subject`,
`/v1/srr/object`, and `/v1/srr/predicate` routes; they use the host-injected
principal resolver and authorizer, or the persistent Oracle authority registry
when passed as `authority=`, and deny by default.

## Semantics

- A triple is an assertion, not proof of existence, reachability, capability,
  authority, or permission.
- IRI and literal terms remain distinct.
- Namespace isolation is mandatory.
- Active reads include only `recorded` assertions; historical reads are an
  explicit local adapter option.
- Lifecycle changes append to the canonical Oracle event log and the schema-validated governance event ledger.
- The configured local owner principal is a bootstrap boundary tied to local configuration/database access, not proof of the human operator.
- Kernel JSON keeps the prior externally tagged `Iri` / `Literal` term
  representation and provenance fields.

The former standalone SQLite SRR schema from PR #6 is superseded by this
facade. Do not reintroduce a parallel assertions/lifecycle database.
