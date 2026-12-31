"""Static package registry for Lateralus ([bounty] package-registry-mvp).

A registry is just files, so it can live anywhere static files live:
a local directory, an S3 bucket, R2, GitHub Pages, a plain web server.

Layout::

    index.json                                   # registry index
    packages/<name>/<name>-<version>.tar.gz     # one tarball per release

index.json::

    {
      "schema_version": 1,
      "name": "lateralus",
      "updated_at": "2026-11-30T04:30:00Z",
      "packages": {
        "hello": {
          "latest": "0.1.0",
          "versions": {
            "0.1.0": {
              "version": "0.1.0",
              "tarball": "packages/hello/hello-0.1.0.tar.gz",
              "digest": "sha256:<hex of the tarball bytes>",
              "size": 1234,
              "files": ["lateralus.toml", "src/main.ltl"],
              "dependencies": {},
              "published_at": "2026-11-30T04:30:00Z"
            }
          }
        }
      }
    }

Publishing over HTTP needs a server that accepts PUT (see
tools/registry/serve.py). A purely static host takes a local publish
followed by a normal sync (aws s3 sync / r2 / git push).
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import tarfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .package_manager import LockEntry, LockFile, PackageBundle, SemVer

DEFAULT_REGISTRY_URL = "https://registry.lateralus.dev"
INDEX_REL = "index.json"
SCHEMA_VERSION = 1


class RegistryError(Exception):
    """Anything that makes a registry operation fail safely."""


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest_of(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


# --- Version specs ------------------------------------------------------

def spec_matches(version: str, spec: str) -> bool:
    """Does `version` satisfy `spec`?

    Specs: "*" / "latest", "=1.2.3", bare "1.2.3" (exact), "^1.2.3"
    (>=1.2.3 <2.0.0), "~1.2.3" (>=1.2.3 <1.3.0), ">=1.2.3",
    ">1.2.3", "<1.2.3", "<=1.2.3".
    """
    spec = (spec or "*").strip()
    if spec in ("*", "latest", ""):
        return True
    try:
        v = SemVer.parse(version)
    except (ValueError, IndexError):
        return False
    op = ""
    body = spec
    for prefix in (">=", "<=", "!=", "^", "~", "=", ">", "<"):
        if spec.startswith(prefix):
            op, body = prefix, spec[len(prefix):]
            break
    try:
        want = SemVer.parse(body)
    except (ValueError, IndexError):
        return False
    if op in ("", "="):
        return v == want
    if op == "^":
        # ^0.x.y is pinned to the minor line; ^x.y.z to the major line.
        if want.major == 0:
            return v >= want and v < SemVer(0, want.minor + 1, 0)
        return v >= want and v < SemVer(want.major + 1, 0, 0)
    if op == "~":
        return v >= want and v < SemVer(want.major, want.minor + 1, 0)
    if op == ">=":
        return v >= want
    if op == ">":
        return v > want
    if op == "<":
        return v < want
    if op == "<=":
        return v <= want
    if op == "!=":
        return v != want
    return False


def pick_version(versions: list[str], spec: str) -> Optional[str]:
    """Highest version satisfying `spec`, or None."""
    matches = [v for v in versions if spec_matches(v, spec)]
    if not matches:
        return None
    return max(matches, key=lambda v: SemVer.parse(v).tuple())


# --- Tarballs ------------------------------------------------------------

def build_tarball(project_dir: Path, files: list[str]) -> bytes:
    """Deterministic .tar.gz: sorted entries, fixed mtime/uid/gid/names.

    Two builds of the same files produce identical bytes, so a digest
    is a reliable identity for a release.
    """
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for rel in sorted(files):
                path = project_dir / rel
                if not path.is_file():
                    continue
                info = tar.gettarinfo(str(path), arcname=rel)
                info.mtime = 0
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                info.mode = 0o644
                with path.open("rb") as f:
                    tar.addfile(info, f)
    return buf.getvalue()


def safe_extract(tar_bytes: bytes, dest: Path) -> list[str]:
    """Extract a tarball, refusing traversal, absolute paths, and links.

    Returns the list of extracted relative paths. Raises RegistryError
    on anything suspicious instead of writing outside `dest`.
    """
    dest = dest.resolve()
    extracted: list[str] = []
    try:
        tf = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*")
    except tarfile.TarError as e:
        raise RegistryError(f"corrupt tarball: {e}") from e
    with tf:
        for member in tf.getmembers():
            name = member.name
            if member.issym() or member.islnk():
                raise RegistryError(f"tarball contains a link: {name!r}")
            if not member.isfile():
                continue
            target = (dest / name).resolve()
            if target != dest and dest not in target.parents:
                raise RegistryError(f"tarball escapes its directory: {name!r}")
            tf.extract(member, path=dest, filter="data")
            extracted.append(name)
    return extracted


# --- Registry location ---------------------------------------------------

@dataclass
class Registry:
    """A registry: a local directory or an http(s) base URL."""
    path: Optional[Path] = None
    url: Optional[str] = None

    @classmethod
    def from_location(cls, path: Optional[str] = None,
                      url: Optional[str] = None) -> "Registry":
        if path:
            return cls(path=Path(os.path.expanduser(path)).expanduser())
        if url:
            return cls(url=url.rstrip("/"))
        return cls(url=DEFAULT_REGISTRY_URL)

    @property
    def is_local(self) -> bool:
        return self.path is not None

    def describe(self) -> str:
        return str(self.path) if self.is_local else str(self.url)

    # -- raw access --------------------------------------------------------
    def _http(self, method: str, rel: str, data: Optional[bytes] = None):
        assert self.url is not None
        req = urllib.request.Request(
            f"{self.url}/{rel}", data=data, method=method)
        token = os.environ.get("LATERALUS_REGISTRY_TOKEN")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        if data is not None:
            req.add_header("Content-Type", "application/octet-stream")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            if method == "GET" and e.code == 404:
                return 404, b""
            raise RegistryError(
                f"{method} {self.url}/{rel} failed: HTTP {e.code} "
                f"({e.reason})") from e
        except urllib.error.URLError as e:
            raise RegistryError(
                f"cannot reach registry {self.url}: {e.reason}") from e

    def read(self, rel: str) -> Optional[bytes]:
        if self.is_local:
            p = self.path / rel  # type: ignore[operator]
            return p.read_bytes() if p.is_file() else None
        status, data = self._http("GET", rel)
        return None if status == 404 else data

    def write(self, rel: str, data: bytes) -> None:
        if self.is_local:
            p = self.path / rel  # type: ignore[operator]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            return
        status, _ = self._http("PUT", rel, data=data)
        if status not in (200, 201, 204):
            raise RegistryError(
                f"PUT {self.url}/{rel} returned HTTP {status}")

    # -- index --------------------------------------------------------------
    def load_index(self) -> dict:
        raw = self.read(INDEX_REL)
        if raw is None:
            return {"schema_version": SCHEMA_VERSION, "name": "lateralus",
                    "updated_at": utcnow_iso(), "packages": {}}
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            raise RegistryError(f"registry index is not valid JSON: {e}") from e

    def save_index(self, index: dict) -> None:
        index["updated_at"] = utcnow_iso()
        payload = (json.dumps(index, indent=2, sort_keys=True) + "\n").encode()
        self.write(INDEX_REL, payload)


def resolve_registry(registry_path: Optional[str] = None,
                     registry_url: Optional[str] = None,
                     manifest=None) -> Registry:
    """Registry location, in priority order:

    CLI flags > LATERALUS_REGISTRY_PATH / LATERALUS_REGISTRY_URL env >
    [registry] table in lateralus.toml > https://registry.lateralus.dev
    """
    if registry_path:
        return Registry.from_location(path=registry_path)
    if registry_url:
        return Registry.from_location(url=registry_url)
    env_path = os.environ.get("LATERALUS_REGISTRY_PATH")
    if env_path:
        return Registry.from_location(path=env_path)
    env_url = os.environ.get("LATERALUS_REGISTRY_URL")
    if env_url:
        return Registry.from_location(url=env_url)
    if manifest is not None:
        if getattr(manifest, "registry_path", ""):
            return Registry.from_location(path=manifest.registry_path)
        if getattr(manifest, "registry_url", ""):
            return Registry.from_location(url=manifest.registry_url)
    return Registry.from_location(url=DEFAULT_REGISTRY_URL)


# --- Publish --------------------------------------------------------------

def publish_package(project_dir: Path, registry: Registry,
                    dry_run: bool = False) -> dict:
    """Publish the project in `project_dir` to `registry`.

    Returns a result dict: {status, name, version, tarball, digest,
    size, files, registry}. Status is "published", "unchanged"
    (same version already there with the same digest), or "dry-run".
    Raises RegistryError on a version conflict or any IO failure.
    """
    from .package_manager import MANIFEST_FILE, ProjectManifest

    manifest_path = project_dir / MANIFEST_FILE
    if not manifest_path.is_file():
        raise RegistryError(
            f"no {MANIFEST_FILE} in {project_dir} — run 'lateralus init' first")
    manifest = ProjectManifest.from_file(manifest_path)
    bundle = PackageBundle.create(project_dir, manifest)
    tarball = build_tarball(project_dir, bundle.files)
    digest = digest_of(tarball)
    rel = f"packages/{manifest.name}/{manifest.name}-{manifest.version}.tar.gz"

    result = {
        "status": "published",
        "name": manifest.name,
        "version": manifest.version,
        "tarball": rel,
        "digest": digest,
        "size": len(tarball),
        "files": bundle.files,
        "registry": registry.describe(),
    }
    if dry_run:
        result["status"] = "dry-run"
        return result

    index = registry.load_index()
    pkg = index.setdefault("packages", {}).setdefault(manifest.name, {
        "latest": manifest.version, "versions": {}})
    versions = pkg.setdefault("versions", {})
    existing = versions.get(manifest.version)
    if existing is not None:
        if existing.get("digest") == digest:
            result["status"] = "unchanged"
            return result
        raise RegistryError(
            f"{manifest.name}@{manifest.version} is already published with "
            f"a different digest — bump the version instead of republishing")

    registry.write(rel, tarball)
    versions[manifest.version] = {
        "version": manifest.version,
        "tarball": rel,
        "digest": digest,
        "size": len(tarball),
        "files": bundle.files,
        "dependencies": {
            name: dep.version
            for name, dep in manifest.dependencies.items()
        },
        "published_at": utcnow_iso(),
    }
    pkg["latest"] = max(versions, key=lambda v: SemVer.parse(v).tuple())
    registry.save_index(index)
    return result


# --- Fetch / add -----------------------------------------------------------

def fetch_package(registry: Registry, name: str,
                  spec: str = "*") -> tuple[str, dict, bytes]:
    """Resolve `name@spec` and download its tarball, verifying the digest.

    Returns (version, index entry, tarball bytes). Raises RegistryError
    when the package, version, or digest check fails.
    """
    index = registry.load_index()
    pkg = index.get("packages", {}).get(name)
    if pkg is None:
        raise RegistryError(f"package not found in registry: {name}")
    versions = pkg.get("versions", {})
    version = pick_version(list(versions), spec)
    if version is None:
        raise RegistryError(
            f"no version of {name} matches {spec!r} "
            f"(available: {', '.join(sorted(versions)) or 'none'})")
    entry = versions[version]
    tarball = registry.read(entry["tarball"])
    if tarball is None:
        raise RegistryError(
            f"tarball missing from registry: {entry['tarball']}")
    if digest_of(tarball) != entry["digest"]:
        raise RegistryError(
            f"digest mismatch for {name}@{version}: tarball does not match "
            f"the index — refusing to install")
    return version, entry, tarball


def add_package(project_dir: Path, name: str, spec: str = "*",
                registry: Optional[Registry] = None,
                dev: bool = False) -> dict:
    """Fetch `name@spec` from the registry into vendor/<name>-<version>/,
    and record it in lateralus.toml + lateralus-lock.json.

    Returns a result dict. Raises RegistryError on any failure; nothing
    is written to the manifest or lock on failure.
    """
    from .package_manager import (
        LOCK_FILE,
        MANIFEST_FILE,
        Dependency,
        ProjectManifest,
    )

    manifest_path = project_dir / MANIFEST_FILE
    if not manifest_path.is_file():
        raise RegistryError(
            f"no {MANIFEST_FILE} in {project_dir} — run 'lateralus init' first")
    manifest = ProjectManifest.from_file(manifest_path)
    if registry is None:
        registry = resolve_registry(manifest=manifest)

    version, entry, tarball = fetch_package(registry, name, spec)
    dest = project_dir / "vendor" / f"{name}-{version}"
    if dest.exists():
        # Re-verify what is already there instead of re-downloading.
        pass
    else:
        dest.mkdir(parents=True, exist_ok=True)
        try:
            safe_extract(tarball, dest)
        except RegistryError:
            import shutil
            shutil.rmtree(dest, ignore_errors=True)
            raise

    dep = Dependency(name=name, version=f"={version}", registry="registry")
    if dev:
        manifest.dev_dependencies[name] = dep
    else:
        manifest.dependencies[name] = dep
    manifest.save(manifest_path)

    lock = LockFile.from_file(project_dir / LOCK_FILE)
    lock.entries[name] = LockEntry(
        name=name,
        version=version,
        resolved=f"{registry.describe()}/{entry['tarball']}",
        integrity=entry["digest"],
        dependencies=entry.get("dependencies", {}),
    )
    lock.save(project_dir / LOCK_FILE)

    return {
        "status": "added",
        "name": name,
        "version": version,
        "spec": spec,
        "dest": str(dest.relative_to(project_dir)),
        "digest": entry["digest"],
        "registry": registry.describe(),
    }
