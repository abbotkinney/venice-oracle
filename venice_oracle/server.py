"""Loopback-only, read-only Oracle status API and dashboard server."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .federation import OracleStore

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard" / "index.html"

def validate_bind_host(host):
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("status server is loopback-only; remote access needs a separately reviewed authenticated proxy")

def make_handler(store, dashboard_path=DASHBOARD):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type):
            raw = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)
        def do_GET(self):
            if self.path == "/healthz":
                return self._send(200, '{"status":"ok","mode":"read-only"}', "application/json")
            if self.path == "/v1/status":
                return self._send(200, json.dumps(store.status(), sort_keys=True), "application/json")
            if self.path in ("/", "/index.html"):
                try:
                    return self._send(200, Path(dashboard_path).read_bytes(), "text/html; charset=utf-8")
                except OSError:
                    return self._send(404, "dashboard unavailable", "text/plain; charset=utf-8")
            return self._send(404, '{"error":"not_found"}', "application/json")
        def do_POST(self): return self._send(405, '{"error":"read_only"}', "application/json")
        def do_PUT(self): return self._send(405, '{"error":"read_only"}', "application/json")
        def do_DELETE(self): return self._send(405, '{"error":"read_only"}', "application/json")
        def log_message(self, fmt, *args): pass
    return Handler

def main():
    parser = argparse.ArgumentParser(description="Run the local read-only Venice Oracle status page")
    parser.add_argument("--db", default="./venice-oracle.sqlite")
    parser.add_argument("--local-peer-id", required=True)
    parser.add_argument("--owner-principal-id", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try: validate_bind_host(args.host)
    except ValueError as exc: parser.error(str(exc))
    store = OracleStore(args.db, local_peer_id=args.local_peer_id, owner_principal_id=args.owner_principal_id)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(store))
    try: server.serve_forever()
    finally:
        server.server_close()
        store.close()

if __name__ == "__main__":
    main()
