"""Read-only WSGI surface for the local Oracle assertion store.

Authentication and namespace authorization are injected by the embedding host.
The default resolver and authorizer deny access; request headers are never
accepted as proof of identity.
"""
from __future__ import annotations
import json
from typing import Any, Callable, Mapping
from urllib.parse import parse_qs, unquote

try:
    from .store import OracleAssertionStore
except ImportError:  # direct execution from prototypes/oracle_store
    from store import OracleAssertionStore

PrincipalResolver = Callable[[Mapping[str, Any]], str | None]
Authorizer = Callable[[str, str, str], bool]


def _deny_principal(_environ: Mapping[str, Any]) -> str | None:
    return None


def _deny_authorization(_principal: str, _action: str, _namespace: str) -> bool:
    return False


def _kernel_term(item: Mapping[str, Any]) -> dict[str, Any]:
    if item["term_type"] == "iri":
        return {"Iri": item["value"]}
    return {"Literal": {
        "value": item["value"], "datatype": item.get("datatype"),
        "language": item.get("language"),
    }}


def create_app(
    store: OracleAssertionStore,
    *,
    principal_resolver: PrincipalResolver = _deny_principal,
    authorize: Authorizer | None = None,
    authority: Any = None,
    max_page_size: int = 100,
):
    """Create a WSGI app; callers inject trusted identity and either host policy or Oracle grants."""
    if not 1 <= max_page_size <= 500:
        raise ValueError("max_page_size must be between 1 and 500")
    if authority is not None:
        if getattr(authority, "store", None) is not store or not callable(getattr(authority, "authorize", None)):
            raise ValueError("authority registry must share the canonical Oracle store")
        effective_authorize = lambda principal, action, namespace: authority.authorize(
            principal, action, "namespace", namespace
        )
    else:
        effective_authorize = authorize or _deny_authorization

    def app(environ, start_response):
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = unquote(environ.get("PATH_INFO", "/"))
        query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)

        def respond(status: str, payload: dict[str, Any]):
            body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            start_response(status, [
                ("Content-Type", "application/json; charset=utf-8"),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
            ])
            return [body]

        if method == "GET" and path == "/health":
            return respond("200 OK", {"status": "ok", "service": "venice-oracle-assertion-api", "read_only": True})
        if method != "GET":
            return respond("405 Method Not Allowed", {"error": "method_not_allowed"})

        principal = principal_resolver(environ)
        if not principal:
            return respond("401 Unauthorized", {"error": "authentication_required"})

        if path.startswith("/v1/assertions/"):
            assertion_id = path[len("/v1/assertions/"):]
            if not assertion_id:
                return respond("400 Bad Request", {"error": "assertion_id_required"})
            try:
                record = store.get_assertion(assertion_id)
            except KeyError:
                return respond("404 Not Found", {"error": "not_found"})
            namespace = record["graph"]["namespace_id"]
            if not effective_authorize(principal, "assertion.read", namespace):
                return respond("404 Not Found", {"error": "not_found"})
            return respond("200 OK", {"assertion": record})

        if path == "/v1/relationships/incoming":
            target = (query.get("target") or [""])[0]
            namespace = (query.get("namespace_id") or [""])[0]
            graph = (query.get("graph_id") or [None])[0]
            raw_limit = (query.get("limit") or ["100"])[0]
            if not target or not namespace:
                return respond("400 Bad Request", {"error": "target_and_namespace_id_required"})
            try:
                limit = int(raw_limit)
            except ValueError:
                return respond("400 Bad Request", {"error": "invalid_limit"})
            if not 1 <= limit <= max_page_size:
                return respond("400 Bad Request", {"error": "limit_out_of_range", "max_page_size": max_page_size})
            if not effective_authorize(principal, "relationship.read", namespace):
                return respond("404 Not Found", {"error": "not_found"})
            rows = store.reverse_lookup(
                {"term_type": "iri", "value": target},
                namespace_id=namespace, graph_id=graph, limit=limit,
            )
            return respond("200 OK", {"items": rows, "count": len(rows), "limit": limit})

        # Kernel-compatible SRR queries. Namespace is mandatory and every
        # request passes through the host's trusted principal/authorizer.
        if path in ("/v1/srr/subject", "/v1/srr/object", "/v1/srr/predicate"):
            namespace = (query.get("namespace_id") or [""])[0]
            value = (query.get("value") or [""])[0]
            kind = (query.get("kind") or ["iri"])[0]
            datatype = (query.get("datatype") or [None])[0]
            language = (query.get("language") or [None])[0]
            graph = (query.get("graph_id") or [None])[0]
            raw_limit = (query.get("limit") or ["50"])[0]
            if not namespace or not value:
                return respond("400 Bad Request", {"error": "namespace_id_and_value_required"})
            try:
                limit = int(raw_limit)
                term = {"term_type": kind, "value": value}
                if kind == "literal":
                    if datatype is not None: term["datatype"] = datatype
                    if language is not None: term["language"] = language
                if (kind not in ("iri", "literal") or len(value) > 2048
                        or (kind == "iri" and (datatype is not None or language is not None))
                        or (kind == "literal" and datatype is not None and language is not None)):
                    raise ValueError("invalid typed term")
            except ValueError:
                return respond("400 Bad Request", {"error": "invalid_term_or_limit"})
            if not 1 <= limit <= max_page_size:
                return respond("400 Bad Request", {"error": "limit_out_of_range", "max_page_size": max_page_size})
            if path != "/v1/srr/object" and kind != "iri":
                return respond("400 Bad Request", {"error": "subject_and_predicate_require_iri"})
            if not effective_authorize(principal, "assertion.read", namespace):
                return respond("404 Not Found", {"error": "not_found"})
            field = path.rsplit("/", 1)[-1]
            try:
                rows = store.find(**{field: term}, namespace_id=namespace, graph_id=graph,
                                  include_statuses=("recorded",), limit=limit)
            except ValueError:
                return respond("400 Bad Request", {"error": "invalid_query"})
            items = [{
                "assertion_id": row["assertion_id"],
                "namespace_id": row["graph"]["namespace_id"],
                "graph_id": row["graph"]["graph_id"],
                "subject": _kernel_term(row["triple"]["subject"]),
                "predicate": _kernel_term(row["triple"]["predicate"]),
                "object": _kernel_term(row["triple"]["object"]),
                "provenance": {
                    "asserted_by": row["reporter"]["principal_id"],
                    "asserted_at": row["validity"]["asserted_at"],
                    "source_ref": row["reporter"].get("source_ref", ""),
                    "schema_version": row["semantics"]["schema_version"],
                    "evidence": row.get("evidence", []),
                },
                "lifecycle": row["current_status"],
            } for row in rows]
            return respond("200 OK", {"assertions": items, "count": len(items), "limit": limit})

        return respond("404 Not Found", {"error": "not_found"})

    return app
