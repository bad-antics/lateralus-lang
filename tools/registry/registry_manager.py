#!/usr/bin/env python3
"""
Lateralus Package Registry Manager & Static Scaffold
====================================================
Utility for initializing, indexing, serving, and managing static package registries.

Usage:
    python registry_manager.py init <dir>
    python registry_manager.py reindex <dir>
    python registry_manager.py add-tarball <dir> <tarball>
    python registry_manager.py serve <dir> [--port 8080] [--host 127.0.0.1]
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import http.server
import json
import os
import shutil
import sys
import tarfile
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA_VERSION = 1
DEFAULT_REGISTRY_NAME = "lateralus-package-registry"


def init_registry(registry_dir: Path, name: str = DEFAULT_REGISTRY_NAME) -> Path:
    """Initialize a static registry directory structure."""
    registry_dir = Path(registry_dir)
    packages_dir = registry_dir / "packages"
    packages_dir.mkdir(parents=True, exist_ok=True)

    index_path = registry_dir / "index.json"
    if not index_path.exists():
        index_data = {
            "schema_version": SCHEMA_VERSION,
            "name": name,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "packages": {},
        }
        index_path.write_text(json.dumps(index_data, indent=2), encoding="utf-8")

    return registry_dir


def load_index(registry_dir: Path) -> dict:
    """Load registry index.json."""
    index_path = Path(registry_dir) / "index.json"
    if not index_path.exists():
        return {
            "schema_version": SCHEMA_VERSION,
            "name": DEFAULT_REGISTRY_NAME,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "packages": {},
        }
    try:
        return json.loads(index_path.read_text(encoding="utf-8"))
    except Exception:
        return {
            "schema_version": SCHEMA_VERSION,
            "name": DEFAULT_REGISTRY_NAME,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "packages": {},
        }


def save_index(registry_dir: Path, index_data: dict) -> Path:
    """Save index.json atomically."""
    index_path = Path(registry_dir) / "index.json"
    index_data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    tmp_path = index_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(index_data, indent=2), encoding="utf-8")
    tmp_path.replace(index_path)
    return index_path


def compute_sha256(file_path: Path) -> str:
    """Compute sha256 checksum with sha256- prefix."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return f"sha256-{h.hexdigest()}"


def register_package(
    registry_dir: Path,
    tarball_path: Path,
    name: str,
    version: str,
    description: str = "",
    main_file: str = "src/main.ltl",
    dependencies: Optional[Dict[str, Any]] = None,
    sha256_hash: Optional[str] = None,
) -> dict:
    """Register or update a package in the static registry."""
    registry_dir = Path(registry_dir)
    tarball_path = Path(tarball_path)

    if not sha256_hash:
        sha256_hash = compute_sha256(tarball_path)

    pkg_dir = registry_dir / "packages" / name / version
    pkg_dir.mkdir(parents=True, exist_ok=True)

    dest_tarball = pkg_dir / f"{name}-{version}.tar.gz"
    if tarball_path.resolve() != dest_tarball.resolve():
        shutil.copy2(tarball_path, dest_tarball)

    rel_tarball_path = f"packages/{name}/{version}/{name}-{version}.tar.gz"
    size = dest_tarball.stat().st_size

    index_data = load_index(registry_dir)
    packages = index_data.setdefault("packages", {})

    pkg_entry = packages.setdefault(
        name,
        {
            "name": name,
            "description": description,
            "latest": version,
            "versions": {},
        },
    )

    pkg_entry["latest"] = version
    if description and not pkg_entry.get("description"):
        pkg_entry["description"] = description

    pkg_entry["versions"][version] = {
        "version": version,
        "tarball": rel_tarball_path,
        "sha256": sha256_hash,
        "size": size,
        "main": main_file,
        "dependencies": dependencies or {},
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }

    save_index(registry_dir, index_data)
    return pkg_entry["versions"][version]


def reindex(registry_dir: Path) -> dict:
    """Scan packages/ directory and rebuild index.json from existing tarballs."""
    registry_dir = Path(registry_dir)
    packages_dir = registry_dir / "packages"
    index_data = {
        "schema_version": SCHEMA_VERSION,
        "name": DEFAULT_REGISTRY_NAME,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "packages": {},
    }

    if not packages_dir.exists():
        save_index(registry_dir, index_data)
        return index_data

    for pkg_name_dir in sorted(packages_dir.iterdir()):
        if not pkg_name_dir.is_dir():
            continue
        pkg_name = pkg_name_dir.name
        for ver_dir in sorted(pkg_name_dir.iterdir()):
            if not ver_dir.is_dir():
                continue
            version = ver_dir.name
            tarball = ver_dir / f"{pkg_name}-{version}.tar.gz"
            if not tarball.exists():
                tarballs = list(ver_dir.glob("*.tar.gz"))
                if not tarballs:
                    continue
                tarball = tarballs[0]

            sha256_hash = compute_sha256(tarball)
            desc = ""
            main_file = "src/main.ltl"
            deps = {}

            # Try to read lateralus.toml or lateralus.json from tarball
            try:
                with tarfile.open(tarball, "r:gz") as tar:
                    for member in tar.getmembers():
                        if member.name.endswith("lateralus.toml") or member.name.endswith("lateralus.json"):
                            f = tar.extractfile(member)
                            if f:
                                content = f.read().decode("utf-8", errors="ignore")
                                for line in content.splitlines():
                                    line_str = line.strip()
                                    if line_str.startswith("description"):
                                        parts = line_str.split("=", 1)
                                        if len(parts) == 2:
                                            desc = parts[1].strip().strip('"\'')
                                    elif line_str.startswith("main"):
                                        parts = line_str.split("=", 1)
                                        if len(parts) == 2:
                                            main_file = parts[1].strip().strip('"\'')
            except Exception:
                pass

            register_package(
                registry_dir=registry_dir,
                tarball_path=tarball,
                name=pkg_name,
                version=version,
                description=desc,
                main_file=main_file,
                dependencies=deps,
                sha256_hash=sha256_hash,
            )

    return load_index(registry_dir)


class RegistryHTTPHandler(http.server.SimpleHTTPRequestHandler):
    """Static file server with PUT/POST publish endpoint."""

    registry_dir: Path = Path(".")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(self.registry_dir), **kwargs)

    def do_POST(self):
        """Handle publish requests: /api/publish or /publish."""
        if self.path.rstrip("/") in ("/publish", "/api/publish"):
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error": "Empty body"}')
                return

            body = self.rfile.read(content_length)
            try:
                # Check if JSON payload with metadata and base64 or multipart
                data = json.loads(body.decode("utf-8"))
                name = data["name"]
                version = data["version"]
                import base64
                tarball_bytes = base64.b64decode(data["tarball_base64"])
                tmp_tar = Path(self.registry_dir) / f".tmp_{name}_{version}.tar.gz"
                tmp_tar.write_bytes(tarball_bytes)
                ver_entry = register_package(
                    registry_dir=self.registry_dir,
                    tarball_path=tmp_tar,
                    name=name,
                    version=version,
                    description=data.get("description", ""),
                    main_file=data.get("main", "src/main.ltl"),
                    dependencies=data.get("dependencies", {}),
                    sha256_hash=data.get("sha256"),
                )
                if tmp_tar.exists():
                    tmp_tar.unlink()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "ok", "package": ver_entry}).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()


def run_server(registry_dir: Path, host: str = "127.0.0.1", port: int = 8080):
    """Start local registry HTTP server."""
    init_registry(registry_dir)
    RegistryHTTPHandler.registry_dir = registry_dir
    server_address = (host, port)
    httpd = http.server.HTTPServer(server_address, RegistryHTTPHandler)
    print(f"Lateralus Package Registry server running at http://{host}:{port}/")
    print(f"Serving files from: {registry_dir.resolve()}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
        httpd.server_close()


def main():
    p = argparse.ArgumentParser(description="Lateralus Package Registry Manager")
    sub = p.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Initialize registry structure")
    init_p.add_argument("dir", nargs="?", default=".", help="Directory to initialize")
    init_p.add_argument("--name", default=DEFAULT_REGISTRY_NAME, help="Registry name")

    reindex_p = sub.add_parser("reindex", help="Rebuild index.json from disk")
    reindex_p.add_argument("dir", nargs="?", default=".", help="Registry directory")

    serve_p = sub.add_parser("serve", help="Run local HTTP registry server")
    serve_p.add_argument("dir", nargs="?", default=".", help="Registry directory")
    serve_p.add_argument("--host", default="127.0.0.1", help="Host interface")
    serve_p.add_argument("--port", type=int, default=8080, help="Port number")

    args = p.parse_args()
    target_dir = Path(args.dir)

    if args.command == "init":
        init_registry(target_dir, args.name)
        print(f"Initialized registry at {target_dir.resolve()}")
    elif args.command == "reindex":
        idx = reindex(target_dir)
        print(f"Re-indexed {len(idx.get('packages', {}))} packages at {target_dir.resolve()}")
    elif args.command == "serve":
        run_server(target_dir, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
