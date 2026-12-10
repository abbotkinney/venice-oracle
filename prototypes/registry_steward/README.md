# Oracle 0.3 — Offline Registry Steward

**Status:** Prototype on a stacked feature branch; not merged, ratified, or deployed.

This is the first executable Oracle role, limited to a local registry and deterministic in-process fixtures. It does **not** connect to real MCP servers yet. It has no network client, shell execution, subprocess, credential handling, external write adapter, evidence-promotion action, or authority-issuing function.

## Requirements

- Python 3.10+; standard library only.
- Run from the repository root.

## Quick start

The example grant is deliberately proposed, so commands deny by default:

~~~sh
python -m prototypes.registry_steward.cli --grant prototypes/registry_steward/data/example-grant.proposed.json registry-list
~~~

To run the local demonstration, an authorized project owner must review and explicitly activate a local copy of the example grant (set status to active, verify the principal/scope/actions, and set a short expiry). Do not commit an activated grant. Then:

~~~sh
python -m prototypes.registry_steward.cli --grant /secure/local/steward-grant.json registry-list
python -m prototypes.registry_steward.cli --grant /secure/local/steward-grant.json interview urn:venice:oracle:fixture:echo
python -m prototypes.registry_steward.cli evidence-list
~~~

The local SQLite database defaults to oracle-steward.sqlite3; pass --db :memory: for a disposable run.

## Commands

- registry-list: list resources from the local fixture registry.
- interview RESOURCE_ID: compare a fixture's claims with its declared synthetic behavior and append a draft observation plus governance event.
- evidence-list: inspect local draft evidence.

## Evidence semantics

A result is a synthetic fixture observation, not a certification of a live MCP endpoint. A capability claim is kept separate from fixture behavior. Results can be partial/failed. Draft evidence is never promoted automatically. The SQLite journal uses content-derived identifiers and insert-if-absent behavior for replay; it is an application-level append-only convention, not tamper-proof storage.

## Security boundary

The grant evaluator denies on missing/malformed/inactive/expired/revoked grants, principal mismatch, action mismatch, denied actions, delegation, or resource mismatch. The runtime reads only the files under its configured data directory and writes only to its configured local SQLite path. It does not discover URLs, probe LAN hosts, call tools, or invoke operating-system commands.

The included grant is an inert example (status: proposed). Activation is a separate owner action after review; no authority is silently conferred by installing the prototype.
