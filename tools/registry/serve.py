#!/usr/bin/env python3
"""Serve a static Lateralus registry directory, with PUT for publishing.

Usage:
    python3 tools/registry/serve.py [--dir DIR] [--port PORT]

GET serves index.json and packages/ like any static host. PUT accepts
index.json and packages/<name>/<name>-<version>.tar.gz, so
`lateralus publish --registry-url http://localhost:8765` works.

If LATERALUS_REGISTRY_TOKEN is set, PUT requests must carry
`Authorization: Bearer <token>`. Without it, PUT is open — only run
this on a trusted network.
"""
import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class RegistryHandler(SimpleHTTPRequestHandler):
    def do_PUT(self):
        token = os.environ.get("LATERALUS_REGISTRY_TOKEN")
        if token:
            auth = self.headers.get("Authorization", "")
            if auth != f"Bearer {token}":
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b"unauthorized\n")
                return
        rel = self.path.lstrip("/").split("?", 1)[0]
        allowed = rel == "index.json" or (
            rel.startswith("packages/")
            and rel.endswith(".tar.gz")
            and rel.count("/") == 2
        )
        if not allowed:
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"only index.json and packages/*/*.tar.gz accept PUT\n")
            return
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length)
        target = Path(self.directory) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        self.send_response(201)
        self.send_header("Content-Length", "3")
        self.end_headers()
        self.wfile.write(b"ok\n")

    def log_message(self, fmt, *args):
        # Keep the log quiet: one line per request is enough.
        print(f"{self.address_string()} {fmt % args}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="tools/registry/registry",
                        help="Registry directory to serve")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    directory = str(Path(args.dir).resolve())
    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port),
        partial(RegistryHandler, directory=directory))
    print(f"Serving registry {directory} on http://127.0.0.1:{args.port}")
    print("PUT requires Bearer token" if os.environ.get("LATERALUS_REGISTRY_TOKEN")
          else "PUT is unauthenticated (set LATERALUS_REGISTRY_TOKEN to lock it)")
    server.serve_forever()


if __name__ == "__main__":
    main()
