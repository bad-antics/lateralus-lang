#!/usr/bin/env python3
"""Rebuild a registry's index.json from the tarballs in packages/.

Usage:
    python3 tools/registry/build_index.py [--dir DIR]

Scans <dir>/packages/<name>/<name>-<version>.tar.gz, reads each
tarball's embedded lateralus.toml for name/version/dependencies,
computes the sha256 digest, and writes <dir>/index.json in the same
schema `lateralus publish` writes. Useful when tarballs were copied
into a registry by hand (e.g. an S3 sync) or the index was lost.
"""
import argparse
import hashlib
import io
import json
import tarfile
from datetime import datetime, timezone
from pathlib import Path

import tomllib


def utcnow_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_index(registry_dir: Path) -> dict:
    packages: dict = {}
    for tarball in sorted((registry_dir / "packages").rglob("*.tar.gz")):
        data = tarball.read_bytes()
        digest = "sha256:" + hashlib.sha256(data).hexdigest()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
            names = tf.getnames()
            manifest_member = tf.getmember("lateralus.toml")
            manifest = tomllib.loads(
                tf.extractfile(manifest_member).read().decode("utf-8"))
        pkg = manifest.get("package", manifest)
        name = pkg["name"]
        version = pkg["version"]
        deps = manifest.get("dependencies", {})
        dep_versions = {
            k: (v if isinstance(v, str) else v.get("version", "*"))
            for k, v in deps.items()
        }
        entry = {
            "version": version,
            "tarball": str(tarball.relative_to(registry_dir)),
            "digest": digest,
            "size": len(data),
            "files": sorted(names),
            "dependencies": dep_versions,
            "published_at": utcnow_iso(),
        }
        packages.setdefault(name, {"latest": version, "versions": {}})
        packages[name]["versions"][version] = entry
    for name, pkg in packages.items():
        pkg["latest"] = max(pkg["versions"],
                            key=lambda v: tuple(int(x) for x in v.split(".")[:3]))
    return {
        "schema_version": 1,
        "name": "lateralus",
        "updated_at": utcnow_iso(),
        "packages": packages,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="tools/registry/registry",
                        help="Registry directory holding packages/")
    args = parser.parse_args()
    registry_dir = Path(args.dir).resolve()
    index = build_index(registry_dir)
    out = registry_dir / "index.json"
    out.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
    total = sum(len(p["versions"]) for p in index["packages"].values())
    print(f"Rebuilt {out}: {len(index['packages'])} packages, "
          f"{total} versions")


if __name__ == "__main__":
    main()
