"""Read-only WSGI surface for the local Oracle assertion store.

Authentication and namespace authorization are injected by the embedding host.
The default resolver and authorizer deny access; request headers are never
accepted as proof of identity.
"""
from __future__ import annotations
import json
from typing import Any, Callable, Mapping
from urllib.parse import parse_qs, unquote

from store import OracleAssertionStore

PrincipalResolver = Callable[[Mapping[str, Any]], str | None]
Authorizer = Callable[[str, str, str], bool]


def _deny_principal(_environ: Mapping[str, Any]) -> str | None:
    return None


def _deny_authorization(_principal: str, _action: str, _namespace: str) -> bool:
    return False


def create_app(
    store: OracleAssertionStore,
    *,
    principal_resolver: PrincipalResolver = _deny_principal,
    authorize: Authorizer = _deny_authorization,
    max_page_size: int = 100,
):
    """Create a WSGI app; callers must inject trusted identity and policy checks."""
    if not 1 <= max_page_size <= 500:
        raise ValueError("max_page_size must be between 1 and 500")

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
            if not authorize(principal, "assertion.read", namespace):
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
            if not authorize(principal, "relationship.read", namespace):
                return respond("404 Not Found", {"error": "not_found"})
            rows = store.reverse_lookup(
                {"term_type": "iri", "value": target},
                namespace_id=namespace, graph_id=graph, limit=limit,
            )
            return respond("200 OK", {"items": rows, "count": len(rows), "limit": limit})

        return respond("404 Not Found", {"error": "not_found"})

    return app
