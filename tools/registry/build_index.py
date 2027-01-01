#!/usr/bin/env python3
"""Rebuild (or verify) a static registry's index.json from its tarballs.

Usage:
    python3 tools/registry/build_index.py <registry-dir> [--check]

Each ``packages/<name>/<name>-<version>.tar.gz`` is opened, its
embedded ``lateralus.toml`` is read for name/version/description, and
the SHA-256 pin is recomputed from the tarball bytes — the index is
derived data, the tarballs are the truth.  With ``--check`` nothing
is written; the exit code is 1 when the on-disk index disagrees with
the tarballs (missing/extra entries or wrong pins), which makes it
usable as a CI gate before syncing a registry directory to S3/R2/Pages.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

# Allow running from a source checkout without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lateralus_lang.package_manager import parse_toml  # noqa: E402
from lateralus_lang.registry import (  # noqa: E402
    INDEX_FILE,
    dump_index,
    empty_index,
    parse_index,
)


def index_from_tarballs(root: Path) -> dict:
    index = empty_index()
    packages_dir = root / "packages"
    if not packages_dir.is_dir():
        return index
    for tarball in sorted(packages_dir.rglob("*.tar.gz")):
        blob = tarball.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        manifest = _manifest_from_tarball(blob, tarball)
        name, version = manifest["name"], manifest["version"]
        rel = tarball.relative_to(root).as_posix()
        versions = (index["packages"].setdefault(name, {})
                    .setdefault("versions", {}))
        if version in versions and versions[version]["sha256"] != digest:
            raise SystemExit(
                f"conflicting tarballs for {name}@{version}: "
                f"{versions[version]['tarball']} vs {rel}")
        versions[version] = {
            "tarball": rel,
            "sha256": digest,
            "size": len(blob),
            "manifest": manifest,
        }
    return index


def _manifest_from_tarball(blob: bytes, tarball: Path) -> dict:
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for member in tar.getmembers():
            if member.isfile() and member.name.endswith("/lateralus.toml"):
                source = tar.extractfile(member)
                if source is None:
                    break
                data = parse_toml(source.read().decode("utf-8"))
                pkg = data.get("package", {})
                deps = data.get("dependencies", {})
                return {
                    "name": str(pkg.get("name", "")),
                    "version": str(pkg.get("version", "")),
                    "description": str(pkg.get("description", "")),
                    "license": str(pkg.get("license", "MIT")),
                    "main": str(pkg.get("main", "src/main.ltl")),
                    "dependencies": {
                        k: (v if isinstance(v, str)
                            else str(v.get("version", "*")))
                        for k, v in sorted(deps.items())
                    },
                }
    raise SystemExit(f"{tarball}: no lateralus.toml inside tarball")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry_dir", help="Static registry directory")
    parser.add_argument("--check", action="store_true",
                        help="Verify index.json against the tarballs; "
                             "write nothing")
    args = parser.parse_args(argv)

    root = Path(args.registry_dir)
    rebuilt = index_from_tarballs(root)
    index_path = root / INDEX_FILE

    if args.check:
        if not index_path.is_file():
            print(f"{index_path} missing", file=sys.stderr)
            return 1
        current = parse_index(index_path.read_bytes())
        if current == rebuilt:
            count = sum(len(p["versions"])
                        for p in rebuilt["packages"].values())
            print(f"index.json OK ({count} package version(s))")
            return 0
        print("index.json disagrees with the tarballs on disk; "
              "re-run without --check to rebuild", file=sys.stderr)
        return 1

    root.mkdir(parents=True, exist_ok=True)
    index_path.write_bytes(dump_index(rebuilt))
    count = sum(len(p["versions"]) for p in rebuilt["packages"].values())
    print(f"wrote {index_path} ({count} package version(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
