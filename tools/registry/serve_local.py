#!/usr/bin/env python3
"""Serve this registry directory over HTTP for local development.

Usage:
    python3 tools/registry/serve_local.py [port]

Then, in a consumer project:
    LATERALUS_REGISTRY=http://127.0.0.1:8799 lateralus add <name>

Read-only (GET/HEAD) — publishing into a local directory is done with
`lateralus publish --registry <path>`; this server exists so the
http(s):// fetch path can be exercised end to end.
"""
import functools
import http.server
import sys
from pathlib import Path


def main() -> int:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
    root = Path(__file__).resolve().parent
    handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                directory=str(root))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port),
                                         handler) as server:
        print(f"Serving Lateralus registry at http://127.0.0.1:{port}/ "
              f"(root: {root})")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
