"""Loopback-only, read-only status service for the local Venice Oracle database."""
from __future__ import annotations

import argparse
import ipaddress
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote
from wsgiref.simple_server import make_server


DASHBOARD = Path(__file__).resolve().parents[2] / "dashboard"


def _exists(db, table: str) -> bool:
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone() is not None


def status_snapshot(db_path: str | Path, *, now: int | None = None) -> dict:
    path = Path(db_path).resolve()
    uri = "file:" + quote(str(path), safe="/") + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    instant = int(now if now is not None else datetime.now(timezone.utc).timestamp())

    def count(table: str) -> int:
        return int(db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]) if _exists(db, table) else 0

    def rows(table: str, sql: str) -> list[dict]:
        return [dict(row) for row in db.execute(sql).fetchall()] if _exists(db, table) else []

    try:
        local = None
        if _exists(db, "federation_local_identity"):
            row = db.execute(
                "SELECT peer_id,key_id,pinned_at FROM federation_local_identity WHERE singleton=1"
            ).fetchone()
            local = dict(row) if row else None

        peers = []
        if _exists(db, "federation_peer_pins"):
            for row in db.execute(
                """SELECT peer_id,key_id,namespaces_json,revoke_namespaces_json,revoked,pinned_at,
                          revoked_at,revocation_actor,revocation_reason
                   FROM federation_peer_pins ORDER BY peer_id"""
            ).fetchall():
                item = dict(row)
                item["namespaces"] = json.loads(item.pop("namespaces_json"))
                item["revoke_namespaces"] = json.loads(item.pop("revoke_namespaces_json"))
                item["revoked"] = bool(item["revoked"])
                peers.append(item)

        agreements = rows(
            "federation_agreements",
            """SELECT agreement_id,federation_id,local_peer_id,remote_peer_id,status,
                      namespaces_json,revoke_namespaces_json,approved_by,created_at,updated_at
               FROM federation_agreements ORDER BY created_at""",
        )
        for item in agreements:
            item["namespaces"] = json.loads(item.pop("namespaces_json"))
            item["revoke_namespaces"] = json.loads(item.pop("revoke_namespaces_json"))

        memberships = rows(
            "federation_memberships",
            "SELECT federation_id,peer_id,status,agreement_id,joined_at FROM federation_memberships ORDER BY federation_id,peer_id",
        )
        federations = rows(
            "federations",
            "SELECT federation_id,label,status,created_at FROM federations ORDER BY created_at",
        )

        sync = []
        if _exists(db, "federation_peer_state"):
            for row in db.execute(
                "SELECT peer_id,last_success_at,protocol_version,last_bundle_digest FROM federation_peer_state ORDER BY peer_id"
            ).fetchall():
                item = dict(row)
                item["age_seconds"] = max(0, instant - int(item["last_success_at"]))
                item["fresh"] = item["age_seconds"] <= 300
                sync.append(item)

        grants = []
        if _exists(db, "authority_grants"):
            for row in db.execute(
                "SELECT grant_id,principal_id,action,resource_type,resource_id,status,not_before,expires_at,grant_json FROM authority_grants ORDER BY created_at,grant_id"
            ).fetchall():
                item = dict(row)
                try:
                    grant = json.loads(item.pop("grant_json") or "{}")
                    item["issuer_id"] = grant.get("issuer", {}).get("principal_id")
                    item["evidence"] = grant.get("evidence", [])
                    item["revocation_ref"] = grant.get("revocation_ref")
                except (ValueError, TypeError):
                    item.pop("grant_json", None)
                if item["status"] == "active":
                    try:
                        if datetime.fromisoformat(item["expires_at"].replace("Z", "+00:00")).timestamp() <= instant:
                            item["status"] = "expired (effective)"
                    except (ValueError, TypeError, AttributeError):
                        item["status"] = "invalid validity"
                grants.append(item)

        events = []
        if _exists(db, "governance_events"):
            for row in db.execute(
                "SELECT event_json FROM governance_events ORDER BY seq DESC LIMIT 25"
            ).fetchall():
                try:
                    events.append(json.loads(row["event_json"]))
                except (ValueError, TypeError):
                    continue

        sync_by_peer = {item["peer_id"]: item for item in sync}
        sync = [
            sync_by_peer.get(peer["peer_id"], {
                "peer_id": peer["peer_id"], "known": False, "fresh": False,
                "last_success_at": None, "age_seconds": None, "protocol_version": None,
                "last_bundle_digest": None,
            })
            for peer in peers
        ]

        conflicts = rows(
            "federation_conflicts",
            """SELECT peer_id,assertion_id,local_digest,remote_digest,observed_at
               FROM federation_conflicts ORDER BY conflict_id DESC LIMIT 25""",
        )

        return {
            "schema_version": "oracle-status/0.1",
            "generated_at": datetime.fromtimestamp(instant, timezone.utc).isoformat().replace("+00:00", "Z"),
            "local_identity": local,
            "counts": {
                "assertions": count("assertion_records"),
                "lifecycle_events": count("lifecycle_events"),
                "peers": count("federation_peer_pins"),
                "federations": count("federations"),
                "agreements": count("federation_agreements"),
                "memberships": count("federation_memberships"),
                "authority_grants": count("authority_grants"),
                "governance_events": count("governance_events"),
                "sync_receipts": count("federation_inbox"),
                "conflicts": count("federation_conflicts"),
            },
            "peers": peers,
            "federations": federations,
            "agreements": agreements,
            "memberships": memberships,
            "sync_status": sync,
            "authority_grants": grants,
            "conflicts": conflicts,
            "recent_events": events,
            "notes": [
                "Peer pin status means trusted enrollment, not current network reachability.",
                "Sync freshness describes the last accepted signed bundle, not proof that no newer revocation exists.",
                "Imported assertions remain claims; signatures establish node attribution, not truth.",
            ],
        }
    finally:
        db.close()


def create_status_app(db_path: str | Path, *, dashboard_dir: str | Path = DASHBOARD):
    dashboard_dir = Path(dashboard_dir)

    def app(environ, start_response):
        remote = environ.get("REMOTE_ADDR", "")
        try:
            is_loopback = ipaddress.ip_address(remote).is_loopback
        except ValueError:
            is_loopback = False

        def respond(status: str, body: bytes, content_type: str):
            headers = [
                ("Content-Type", content_type),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
                ("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"),
                ("Referrer-Policy", "no-referrer"),
            ]
            start_response(status, headers)
            return [body]

        if not is_loopback:
            return respond("403 Forbidden", b'{"error":"loopback_only"}', "application/json; charset=utf-8")
        if environ.get("REQUEST_METHOD", "GET").upper() != "GET":
            return respond("405 Method Not Allowed", b'{"error":"read_only"}', "application/json; charset=utf-8")

        path = unquote(environ.get("PATH_INFO", "/"))
        if path == "/healthz":
            return respond("200 OK", b'{"status":"ok","mode":"read-only"}', "application/json; charset=utf-8")
        if path == "/v1/status":
            try:
                body = json.dumps(status_snapshot(db_path), sort_keys=True, separators=(",", ":")).encode("utf-8")
                return respond("200 OK", body, "application/json; charset=utf-8")
            except (OSError, sqlite3.Error) as exc:
                body = json.dumps({"error": "status_unavailable", "detail": str(exc)}).encode("utf-8")
                return respond("503 Service Unavailable", body, "application/json; charset=utf-8")
        assets = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/project-status.json": ("project-status.json", "application/json; charset=utf-8"),
        }
        if path not in assets:
            return respond("404 Not Found", b'{"error":"not_found"}', "application/json; charset=utf-8")
        filename, content_type = assets[path]
        try:
            body = (dashboard_dir / filename).read_bytes()
        except OSError:
            return respond("404 Not Found", b'{"error":"dashboard_asset_missing"}', "application/json; charset=utf-8")
        return respond("200 OK", body, content_type)

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the read-only local Venice Oracle dashboard")
    parser.add_argument("--db", default="./venice-oracle.sqlite")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    server = make_server("127.0.0.1", args.port, create_status_app(args.db))
    print(f"Venice Oracle status dashboard: http://127.0.0.1:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
