"""
LATERALUS Static Package Registry — client (registry MVP).

A registry is a *static* directory — no server code required.  It can be
hosted on S3, Cloudflare R2 / Pages, GitHub Pages, or a plain folder on
disk, and has exactly this layout:

    <registry>/
      index.json                          ← every package + release
      packages/<name>-<version>.tar.gz    ← one tarball per release

`index.json` maps each release to the SHA-256 of its tarball:

    {
      "format": 1,
      "packages": {
        "demo": {
          "latest": "0.1.0",
          "versions": {
            "0.1.0": {
              "file": "packages/demo-0.1.0.tar.gz",
              "sha256": "<64 hex chars>",
              "size": 1234,
              "yanked": false
            }
          }
        }
      }
    }

Flows
-----
publish (``lateralus publish``):
    Reads ``lateralus.toml``, packs the project into a *reproducible*
    tarball (sorted entries, zeroed mtimes/owners — the same source tree
    always produces the same bytes, hence the same SHA-256), uploads the
    tarball, and adds the release to ``index.json``.  Releases are
    immutable: re-publishing an existing version is refused unless
    ``force=True`` — that immutability is what makes pinning meaningful.

add (``lateralus add <name>``):
    Resolves the version spec against ``index.json``, downloads the
    tarball, verifies its SHA-256 against the index *and* against the
    pin in ``lateralus-lock.json`` when one exists, unpacks it into the
    workspace's ``vendor/<name>/`` directory, and records the pin.

Registry URL resolution (first hit wins):
    1. explicit ``--registry`` argument
    2. ``LATERALUS_REGISTRY`` environment variable
    3. ``[registry] url = "..."`` in the project's ``lateralus.toml``
    4. ``DEFAULT_REGISTRY``

Transports: local paths and ``file://`` URLs are read/written directly
(build the tree locally, then sync it to S3/R2 — see tools/registry/).
``http(s)://`` registries are read with GET and written with PUT; set
``LATERALUS_REGISTRY_TOKEN`` to send an ``Authorization: Bearer`` header
on writes.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import tarfile
import urllib.request
from pathlib import Path
from typing import Optional

from .package_manager import (
    LOCK_FILE,
    MANIFEST_FILE,
    LockEntry,
    LockFile,
    PackageBundle,
    ProjectManifest,
    SemVer,
    parse_toml,
)

DEFAULT_REGISTRY = "https://registry.lateralus.dev"
INDEX_FILE = "index.json"
INDEX_FORMAT = 1
VENDOR_DIR = "vendor"


class RegistryError(Exception):
    """Raised for any registry failure (transport, integrity, resolution)."""


# --- URL resolution ----------------------------------------------------

def resolve_registry_url(project_dir: Optional[Path] = None,
                         override: Optional[str] = None) -> str:
    """Resolve the registry base URL (see module docstring for order)."""
    if override:
        return override.rstrip("/")
    env = os.environ.get("LATERALUS_REGISTRY")
    if env:
        return env.rstrip("/")
    if project_dir is not None:
        manifest = Path(project_dir) / MANIFEST_FILE
        if manifest.exists():
            try:
                data = parse_toml(manifest.read_text(encoding="utf-8"))
                url = data.get("registry", {}).get("url")
                if url:
                    return str(url).rstrip("/")
            except Exception:
                pass  # a broken manifest must not break URL resolution
    return DEFAULT_REGISTRY


# --- Reproducible tarballs ----------------------------------------------

def build_tarball(project_dir: Path, files: list[str]) -> bytes:
    """Pack *files* (paths relative to *project_dir*) into a .tar.gz whose
    bytes are a pure function of the file contents.

    Reproducibility rules: entries sorted by name, mtime 0, uid/gid 0,
    empty owner names, mode 0644, gzip header mtime 0.  Two builds of the
    same tree therefore produce byte-identical archives and identical
    SHA-256 digests — the property the registry's pinning relies on.
    """
    root = Path(project_dir)
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w") as tar:
        for rel in sorted(files):
            data = (root / rel).read_bytes()
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o644
            info.type = tarfile.REGTYPE
            tar.addfile(info, io.BytesIO(data))
    return gzip.compress(tar_buf.getvalue(), compresslevel=9, mtime=0)


def sha256_hex(data: bytes) -> str:
    """Lowercase hex SHA-256 of *data*."""
    return hashlib.sha256(data).hexdigest()


def tarball_file_name(name: str, version: str) -> str:
    return f"{name}-{version}.tar.gz"


def unpack_tarball(data: bytes, dest: Path) -> list[str]:
    """Unpack a .tar.gz into *dest*, returning the extracted file paths.

    Raises RegistryError on any member that would escape *dest*
    (absolute paths, ``..`` components, links) — a registry tarball is
    untrusted input until its hash has been verified, and stays
    path-confined even after.
    """
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            target = (dest / member.name).resolve()
            if not str(target).startswith(str(dest.resolve())):
                raise RegistryError(
                    f"tarball member escapes destination: {member.name}")
            if member.issym() or member.islnk():
                raise RegistryError(
                    f"tarball member is a link, refusing: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tar.extractfile(member)
            if src is None:
                continue
            target.write_bytes(src.read())
            extracted.append(member.name)
    return extracted


# --- Index ---------------------------------------------------------------

class RegistryIndex:
    """The registry's index.json, in memory."""

    def __init__(self, data: Optional[dict] = None):
        self.data = data if data is not None else {
            "format": INDEX_FORMAT,
            "packages": {},
        }

    @classmethod
    def from_bytes(cls, raw: bytes) -> "RegistryIndex":
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise RegistryError(f"registry index is not valid JSON: {exc}")
        if not isinstance(data, dict) or "packages" not in data:
            raise RegistryError("registry index is missing 'packages'")
        return cls(data)

    def to_bytes(self) -> bytes:
        text = json.dumps(self.data, indent=2, sort_keys=True) + "\n"
        return text.encode("utf-8")

    # -- queries ---------------------------------------------------------
    def has_release(self, name: str, version: str) -> bool:
        pkg = self.data["packages"].get(name, {})
        return version in pkg.get("versions", {})

    def release(self, name: str, version: str) -> Optional[dict]:
        pkg = self.data["packages"].get(name, {})
        return pkg.get("versions", {}).get(version)

    def resolve(self, name: str, spec: str = "*") -> tuple[str, dict]:
        """Resolve *spec* to the highest matching non-yanked release.

        Returns (version, release-entry).  Raises RegistryError when the
        package is unknown or no version satisfies the spec.
        """
        pkg = self.data["packages"].get(name)
        if not pkg:
            raise RegistryError(f"package not found in registry: {name}")
        candidates = []
        for version, entry in pkg.get("versions", {}).items():
            if entry.get("yanked"):
                continue
            try:
                sv = SemVer.parse(version)
            except Exception:
                continue
            if sv.compatible_with(spec or "*"):
                candidates.append((sv, version, entry))
        if not candidates:
            raise RegistryError(
                f"no version of {name} satisfies spec {spec!r}")
        candidates.sort(key=lambda c: c[0].tuple())
        _, version, entry = candidates[-1]
        return version, entry

    # -- mutation --------------------------------------------------------
    def add_release(self, name: str, version: str, file_rel: str,
                    digest: str, size: int,
                    description: str = "") -> dict:
        """Record a new release.  Caller checks has_release() first —
        releases are immutable (see publish_package)."""
        pkg = self.data["packages"].setdefault(
            name, {"versions": {}, "latest": None})
        entry = {
            "file": file_rel,
            "sha256": digest,
            "size": size,
            "yanked": False,
        }
        if description:
            entry["description"] = description
        pkg["versions"][version] = entry
        versions = [v for v, e in pkg["versions"].items()
                    if not e.get("yanked")]
        pkg["latest"] = max(versions, key=lambda v: SemVer.parse(v).tuple())
        return entry


# --- Transport -------------------------------------------------------------

def _is_local(url: str) -> bool:
    return url.startswith("file://") or "://" not in url


def _local_path(url: str) -> Path:
    if url.startswith("file://"):
        return Path(url[len("file://"):])
    return Path(url)


def _join(base: str, rel: str) -> str:
    return base.rstrip("/") + "/" + rel


def read_remote(url: str) -> bytes:
    """GET *url* (local path, file://, or http(s)://)."""
    if _is_local(url):
        path = _local_path(url)
        if not path.exists():
            raise RegistryError(f"registry location not found: {url}")
        return path.read_bytes()
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.read()
    except Exception as exc:
        raise RegistryError(f"failed to read {url}: {exc}")


def write_remote(url: str, data: bytes):
    """Write *data* to *url* (local path, file://, or http(s) PUT)."""
    if _is_local(url):
        path = _local_path(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return
    headers = {"Content-Type": "application/octet-stream"}
    token = os.environ.get("LATERALUS_REGISTRY_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, method="PUT",
                                 headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            if resp.status >= 300:
                raise RegistryError(
                    f"upload to {url} failed: HTTP {resp.status}")
    except RegistryError:
        raise
    except Exception as exc:
        raise RegistryError(f"failed to write {url}: {exc}")


def fetch_index(registry_url: str) -> RegistryIndex:
    """Load index.json from a registry (empty index if none exists yet
    at a local path — publishing into a fresh directory just works)."""
    index_url = _join(registry_url, INDEX_FILE)
    if _is_local(index_url) and not _local_path(index_url).exists():
        return RegistryIndex()
    return RegistryIndex.from_bytes(read_remote(index_url))


# --- Publish ---------------------------------------------------------------

def publish_package(project_dir: Path,
                    registry_url: Optional[str] = None,
                    force: bool = False) -> dict:
    """Pack the project at *project_dir* and publish it to the registry.

    Returns a dict describing the release:
    {name, version, file, sha256, size, registry}.
    Raises RegistryError if the version already exists (immutable
    releases) unless *force* is set.
    """
    project_dir = Path(project_dir)
    manifest_path = project_dir / MANIFEST_FILE
    if not manifest_path.exists():
        raise RegistryError(f"no {MANIFEST_FILE} in {project_dir}")
    manifest = ProjectManifest.from_file(manifest_path)
    registry_url = resolve_registry_url(project_dir, registry_url)

    bundle = PackageBundle.create(project_dir, manifest)
    tarball = build_tarball(project_dir, bundle.files)
    digest = sha256_hex(tarball)
    file_rel = f"packages/{tarball_file_name(manifest.name, manifest.version)}"

    index = fetch_index(registry_url)
    if index.has_release(manifest.name, manifest.version) and not force:
        raise RegistryError(
            f"{manifest.name}@{manifest.version} is already published — "
            "releases are immutable; bump the version or use --force")

    # Tarball first, index second: an index entry must never point at a
    # tarball that is not there yet.
    write_remote(_join(registry_url, file_rel), tarball)
    index.add_release(manifest.name, manifest.version, file_rel, digest,
                      len(tarball), description=manifest.description)
    write_remote(_join(registry_url, INDEX_FILE), index.to_bytes())

    return {
        "name": manifest.name,
        "version": manifest.version,
        "file": file_rel,
        "sha256": digest,
        "size": len(tarball),
        "registry": registry_url,
    }


# --- Fetch / add -------------------------------------------------------------

def fetch_package(name: str, spec: str = "*",
                  registry_url: Optional[str] = None,
                  project_dir: Optional[Path] = None,
                  lock: Optional[LockFile] = None) -> dict:
    """Resolve, download, verify, and unpack a package into vendor/.

    Verification is two-layered:
      1. the tarball's SHA-256 must equal the digest in index.json;
      2. when *lock* (the workspace's lateralus-lock.json) already pins
         this name@version, the digest must equal the pin — a re-published
         or swapped tarball is rejected even if the index agrees with it.

    Returns {name, version, resolved, integrity, files}.
    """
    if project_dir is None:
        raise RegistryError("project_dir is required for fetch_package")
    project_dir = Path(project_dir)
    registry_url = resolve_registry_url(project_dir, registry_url)

    index = fetch_index(registry_url)
    version, entry = index.resolve(name, spec)
    digest = entry["sha256"]

    if lock is not None and name in lock.entries:
        pin = lock.entries[name]
        if pin.version == version and \
                pin.integrity != f"sha256-{digest}":
            raise RegistryError(
                f"pin mismatch for {name}@{version}: lockfile pins "
                f"{pin.integrity}, registry serves sha256-{digest}")

    tarball_url = _join(registry_url, entry["file"])
    data = read_remote(tarball_url)
    actual = sha256_hex(data)
    if actual != digest:
        raise RegistryError(
            f"integrity check failed for {name}@{version}: index says "
            f"sha256-{digest}, downloaded tarball is sha256-{actual}")

    dest = project_dir / VENDOR_DIR / name
    if dest.exists():
        import shutil
        shutil.rmtree(dest)
    files = unpack_tarball(data, dest)

    return {
        "name": name,
        "version": version,
        "resolved": tarball_url,
        "integrity": f"sha256-{digest}",
        "files": files,
    }


def add_dependency(project_dir: Path, name: str, spec: str = "*",
                   registry_url: Optional[str] = None,
                   dev: bool = False) -> dict:
    """Full `lateralus add` flow for a registry dependency: fetch +
    unpack into vendor/, record the dependency in lateralus.toml, and
    pin it in lateralus-lock.json.  Returns the fetch result dict."""
    project_dir = Path(project_dir)
    manifest_path = project_dir / MANIFEST_FILE
    if not manifest_path.exists():
        raise RegistryError(f"no {MANIFEST_FILE} in {project_dir}")
    manifest = ProjectManifest.from_file(manifest_path)

    lock_path = project_dir / LOCK_FILE
    lock = LockFile.from_file(lock_path) if lock_path.exists() else LockFile()

    result = fetch_package(name, spec, registry_url=registry_url,
                           project_dir=project_dir, lock=lock)

    from .package_manager import Dependency
    dep = Dependency(name=name, version=spec)
    if dev:
        manifest.dev_dependencies[name] = dep
    else:
        manifest.dependencies[name] = dep
    manifest.save(manifest_path)

    lock.entries[name] = LockEntry(
        name=name,
        version=result["version"],
        resolved=result["resolved"],
        integrity=result["integrity"],
    )
    lock.save(lock_path)
    return result
