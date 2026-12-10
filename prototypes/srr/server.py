"""Loopback-first, read-only SRR query API for local Kernel adapters."""
from __future__ import annotations
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
try:
    from .sqlite_registry import SQLiteSrrRegistry, assertion_to_rust_json
    from .semantic_relationship_registry import Term, RegistryError
except ImportError:  # direct execution from this prototype directory
    from sqlite_registry import SQLiteSrrRegistry, assertion_to_rust_json
    from semantic_relationship_registry import Term, RegistryError


def make_handler(registry):
    class Handler(BaseHTTPRequestHandler):
        server_version = "VeniceSRR/0.1"
        def _send(self, status, body):
            raw=json.dumps(body,separators=(",",":"),ensure_ascii=True).encode()
            self.send_response(status)
            self.send_header("content-type","application/json; charset=utf-8")
            self.send_header("content-length",str(len(raw)))
            self.send_header("cache-control","no-store")
            self.send_header("x-content-type-options","nosniff")
            self.end_headers()
            self.wfile.write(raw)
        def do_GET(self):
            parsed=urlparse(self.path)
            if parsed.path=="/healthz":
                return self._send(200,{"status":"ok","service":"venice-srr","mode":"read-only"})
            direction=parsed.path.rsplit("/",1)[-1]
            if parsed.path not in ("/v1/srr/subject","/v1/srr/object","/v1/srr/predicate"):
                return self._send(404,{"error":"not found"})
            q=parse_qs(parsed.query,keep_blank_values=True)
            kind=q.get("kind",["iri"])[0]
            value=q.get("value",[""])[0]
            datatype=q.get("datatype",[None])[0]
            language=q.get("language",[None])[0]
            try:
                limit=int(q.get("limit",["50"])[0])
                term=Term(kind,value,datatype,language)
                if direction=="subject": rows=registry.by_subject(term,limit)
                elif direction=="object": rows=registry.by_object(term,limit)
                else: rows=registry.by_predicate(term,limit)
                return self._send(200,{"assertions":[assertion_to_rust_json(row) for row in rows]})
            except (ValueError,RegistryError):
                return self._send(400,{"error":"invalid term or query limit"})
        def do_POST(self): return self._send(405,{"error":"read-only API"})
        def do_PUT(self): return self._send(405,{"error":"read-only API"})
        def do_DELETE(self): return self._send(405,{"error":"read-only API"})
        def log_message(self, fmt, *args): pass
    return Handler


def validate_bind_host(host):
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("SRR API binds to loopback only; use an authenticated TLS reverse proxy for remote access")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default="./venice-srr.sqlite")
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    try:
        validate_bind_host(args.host)
    except ValueError as error:
        parser.error(str(error))
    registry=SQLiteSrrRegistry(args.db)
    server=ThreadingHTTPServer((args.host,args.port),make_handler(registry))
    try: server.serve_forever()
    finally: server.server_close();registry.close()

if __name__=="__main__": main()
