"""
LATERALUS static package registry — publish / add  (package-registry-mvp)

The registry is a plain static directory.  It can live on Cloudflare
Pages, an S3/R2 bucket with static hosting, GitHub Pages, or a local
directory (``file://`` / plain path, which is how the tests run).
There is no registry server and no database:

    <registry>/
        index.json
        packages/<name>/<name>-<version>.tar.gz
        packages/<name>/<name>-<version>.tar.gz.sha256   (sidecar)

``index.json`` (format 1) is the only metadata file:

    {
      "format": 1,
      "packages": {
        "<name>": {
          "versions": {
            "<version>": {
              "tarball": "packages/<name>/<name>-<version>.tar.gz",
              "sha256": "<hex digest of the tarball bytes>",
              "size": 1234,
              "manifest": {"name": ..., "version": ..., ...}
            }
          }
        }
      }
    }

SHA-256 pinning, end to end:

* Tarballs are packed reproducibly (sorted entries, zeroed
  mtime/uid/gid, normalised modes, gzip header mtime 0), so the same
  source tree always produces the same digest.
* ``publish`` records the digest in ``index.json`` and refuses to
  overwrite an already-published version whose digest differs
  (published versions are immutable; re-publishing identical bytes
  is a no-op).
* ``add`` verifies the downloaded bytes against the index digest
  *before* unpacking, optionally against a caller-supplied
  ``--sha256`` pin, and records the digest in
  ``lateralus-lock.json`` plus ``vendor/<name>/.lateralus-package.json``.
  A later ``add`` that would silently change a locked digest is
  refused unless ``--force`` is given.

Transports:

* ``file:///abs/path``, ``file:relative/path`` and plain filesystem
  paths — read and write directly.  This is a complete registry on
  its own and is what CI / offline mirrors use.
* ``https://…`` — ``add`` does plain GETs (any static host works).
  ``publish`` PUTs the tarball, its sidecar and the updated
  ``index.json``; that needs an endpoint that accepts PUT (for
  example a pre-signed-URL gateway or WebDAV in front of the
  bucket).  If ``LATERALUS_REGISTRY_TOKEN`` is set it is sent as a
  Bearer token.  For a plain S3/R2/Pages bucket, publish to a local
  directory first and sync it with ``aws s3 sync`` / ``rclone`` /
  ``wrangler pages deploy`` — see ``tools/registry/README.md``.
* ``s3://bucket/prefix`` — used when ``boto3`` is installed; without
  it this raises a clear error instead of pretending to upload.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import shutil
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Optional

from .package_manager import (
    LOCK_FILE,
    MANIFEST_FILE,
    LockEntry,
    LockFile,
    ProjectManifest,
    SemVer,
    parse_toml,
)

INDEX_FILE = "index.json"
INDEX_FORMAT = 1
VENDOR_DIR = "vendor"
PACKAGE_META_FILE = ".lateralus-package.json"
DEFAULT_REGISTRY = "https://registry.lateralus.dev"

# Package names: lowercase, start with a letter, then letters/digits/-/_.
_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_VERSION_RE = re.compile(
    r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")

# Never packed, whatever the include list says.
_EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".venv", "venv",
    "vendor", "ltl_modules", "build", "dist", ".tox", ".pytest_cache",
}
_EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".ltlc", ".ltbc")
# Packed when no explicit [package] include list is configured.
_DEFAULT_INCLUDE = (
    "src/**/*.ltl", "tests/**/*.ltl", "examples/**/*.ltl",
    "docs/**/*", MANIFEST_FILE, "README*", "LICENSE*", "CHANGELOG*",
)
_MAX_TARBALL_BYTES = 64 * 1024 * 1024
_MAX_UNPACKED_BYTES = 256 * 1024 * 1024
_MAX_MEMBERS = 10000


class RegistryError(Exception):
    """Any registry failure the CLI should report without a traceback."""


# --- Names / versions --------------------------------------------------

def validate_package_name(name: str) -> str:
    if not _NAME_RE.match(name or ""):
        raise RegistryError(
            f"invalid package name {name!r}: must match {_NAME_RE.pattern}")
    return name


def validate_version(version: str) -> str:
    if not _VERSION_RE.match(version or ""):
        raise RegistryError(
            f"invalid version {version!r}: expected MAJOR.MINOR.PATCH"
            " (optional -prerelease / +build)")
    return version


def parse_package_spec(spec: str) -> tuple[str, str]:
    """``name``, ``name@1.2.3`` or ``name@^1.0`` -> (name, version-spec)."""
    if "@" in spec:
        name, _, version_spec = spec.partition("@")
        version_spec = version_spec.strip() or "*"
    else:
        name, version_spec = spec, "*"
    return validate_package_name(name.strip()), version_spec


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- Reproducible packing ----------------------------------------------

def collect_package_files(project_dir: Path,
                          manifest_data: Optional[dict] = None) -> list[str]:
    """Relative POSIX paths to pack, sorted, excludes applied."""
    project_dir = Path(project_dir)
    include: Optional[list] = None
    if manifest_data:
        pkg = manifest_data.get("package", {})
        if isinstance(pkg, dict) and isinstance(pkg.get("include"), list):
            include = [str(p) for p in pkg["include"]]

    found: set[str] = set()
    patterns = include if include else list(_DEFAULT_INCLUDE)
    for pattern in patterns:
        for path in sorted(project_dir.glob(pattern)):
            if path.is_file() and not path.is_symlink():
                found.add(path.relative_to(project_dir).as_posix())
    # The manifest itself is always part of the package: `add` and
    # `tools/registry/build_index.py` read name/version back out of it.
    if (project_dir / MANIFEST_FILE).is_file():
        found.add(MANIFEST_FILE)

    kept = []
    for rel in sorted(found):
        parts = PurePosixPath(rel).parts
        if any(part in _EXCLUDE_DIRS for part in parts[:-1]):
            continue
        if rel.endswith(_EXCLUDE_SUFFIXES):
            continue
        kept.append(rel)
    if MANIFEST_FILE not in kept:
        raise RegistryError(
            f"{MANIFEST_FILE} not found in {project_dir} — nothing to publish")
    return kept


def pack_project(project_dir: Path, manifest: ProjectManifest,
                 manifest_data: Optional[dict] = None) -> tuple[bytes, list[str]]:
    """Pack a project into a reproducible .tar.gz. Returns (bytes, files).

    Reproducible means: entries sorted by path, mtime/uid/gid zeroed,
    uname/gname empty, modes normalised (0644, or 0755 when the source
    file is executable), ustar format, gzip header mtime 0.  Packing
    the same tree twice — even after touching every file — yields
    byte-identical output, which is what makes the SHA-256 pin stable.
    """
    project_dir = Path(project_dir)
    files = collect_package_files(project_dir, manifest_data)
    prefix = f"{manifest.name}-{manifest.version}"

    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w",
                      format=tarfile.USTAR_FORMAT) as tar:
        for rel in files:
            data = (project_dir / rel).read_bytes()
            info = tarfile.TarInfo(name=f"{prefix}/{rel}")
            info.size = len(data)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o755 if os.access(project_dir / rel, os.X_OK) else 0o644
            info.type = tarfile.REGTYPE
            tar.addfile(info, io.BytesIO(data))

    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", compresslevel=9,
                       mtime=0, fileobj=out) as gz:
        gz.write(tar_buf.getvalue())
    return out.getvalue(), files


# --- Index -------------------------------------------------------------

def empty_index() -> dict:
    return {"format": INDEX_FORMAT, "packages": {}}


def parse_index(raw: bytes) -> dict:
    try:
        index = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise RegistryError(f"registry index is not valid JSON: {exc}") from exc
    if not isinstance(index, dict) or index.get("format") != INDEX_FORMAT:
        raise RegistryError(
            f"unsupported registry index format: {index.get('format')!r}"
            f" (expected {INDEX_FORMAT})")
    if not isinstance(index.get("packages"), dict):
        raise RegistryError("registry index has no 'packages' object")
    return index


def dump_index(index: dict) -> bytes:
    """Deterministic serialisation: sorted keys, trailing newline."""
    return (json.dumps(index, indent=2, sort_keys=True) + "\n").encode("utf-8")


def index_entry(index: dict, name: str, version: str) -> Optional[dict]:
    return (index.get("packages", {}).get(name, {})
            .get("versions", {}).get(version))


def resolve_version(index: dict, name: str, spec: str) -> tuple[str, dict]:
    """Pick the highest published version satisfying ``spec``."""
    versions = (index.get("packages", {}).get(name, {})
                .get("versions", {}))
    if not versions:
        raise RegistryError(f"package {name!r} not found in registry index")
    candidates = []
    for version, entry in versions.items():
        try:
            parsed = SemVer.parse(version)
        except (ValueError, IndexError):
            continue
        if parsed.compatible_with(spec):
            # Prereleases only win when the spec names one explicitly.
            if parsed.prerelease and "-" not in spec:
                continue
            candidates.append((parsed.tuple(), version, entry))
    if not candidates:
        available = ", ".join(sorted(versions)) or "none"
        raise RegistryError(
            f"no version of {name!r} satisfies {spec!r} (available: {available})")
    candidates.sort()
    _, version, entry = candidates[-1]
    return version, entry


# --- Transports --------------------------------------------------------

class RegistryTransport:
    """Read/write the static registry layout over one scheme."""

    def read(self, relpath: str) -> Optional[bytes]:
        raise NotImplementedError

    def write(self, relpath: str, data: bytes) -> None:
        raise NotImplementedError

    @property
    def describe(self) -> str:
        raise NotImplementedError


class LocalTransport(RegistryTransport):
    def __init__(self, root: Path):
        self.root = Path(root)

    def _path(self, relpath: str) -> Path:
        # relpath is generated by us, but never trust it blindly.
        dest = (self.root / relpath).resolve()
        if self.root.resolve() not in dest.parents and dest != self.root.resolve():
            raise RegistryError(f"registry path escapes root: {relpath!r}")
        return dest

    def read(self, relpath: str) -> Optional[bytes]:
        path = self._path(relpath)
        return path.read_bytes() if path.is_file() else None

    def write(self, relpath: str, data: bytes) -> None:
        path = self._path(relpath)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write-then-rename so a crashed publish never leaves a
        # truncated tarball/index behind for readers to fetch.
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    @property
    def describe(self) -> str:
        return str(self.root)


class HttpTransport(RegistryTransport):
    def __init__(self, base_url: str):
        self.base = base_url.rstrip("/") + "/"

    def _url(self, relpath: str) -> str:
        return urllib.parse.urljoin(self.base, relpath)

    def read(self, relpath: str) -> Optional[bytes]:
        req = urllib.request.Request(self._url(relpath),
                                     headers={"Accept": "application/json, */*"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read(_MAX_TARBALL_BYTES + 1)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise RegistryError(
                f"GET {self._url(relpath)} failed: HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise RegistryError(
                f"GET {self._url(relpath)} failed: {exc.reason}") from exc
        if len(data) > _MAX_TARBALL_BYTES:
            raise RegistryError(f"{relpath} exceeds {_MAX_TARBALL_BYTES} bytes")
        return data

    def write(self, relpath: str, data: bytes) -> None:
        headers = {"Content-Type": "application/octet-stream"}
        token = os.environ.get("LATERALUS_REGISTRY_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self._url(relpath), data=data,
                                     method="PUT", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                if resp.status not in (200, 201, 204):
                    raise RegistryError(
                        f"PUT {self._url(relpath)}: HTTP {resp.status}")
        except urllib.error.HTTPError as exc:
            raise RegistryError(
                f"PUT {self._url(relpath)} failed: HTTP {exc.code}. "
                "A plain static bucket (S3/R2/Pages) does not accept "
                "PUTs — publish to a local directory and sync it, or "
                "put a pre-signed-URL/WebDAV endpoint in front of the "
                "bucket. See tools/registry/README.md.") from exc
        except urllib.error.URLError as exc:
            raise RegistryError(
                f"PUT {self._url(relpath)} failed: {exc.reason}") from exc

    @property
    def describe(self) -> str:
        return self.base.rstrip("/")


class S3Transport(RegistryTransport):
    """s3://bucket/prefix via boto3, when it is installed."""

    def __init__(self, url: str):
        try:
            import boto3  # type: ignore
        except ImportError as exc:
            raise RegistryError(
                "s3:// registries need boto3 (`pip install boto3`), or "
                "publish to a local directory and `aws s3 sync` it. "
                "See tools/registry/README.md.") from exc
        parsed = urllib.parse.urlparse(url)
        self.bucket = parsed.netloc
        self.prefix = parsed.path.strip("/")
        self._client = boto3.client(
            "s3", endpoint_url=os.environ.get("LATERALUS_REGISTRY_S3_ENDPOINT"))

    def _key(self, relpath: str) -> str:
        return f"{self.prefix}/{relpath}" if self.prefix else relpath

    def read(self, relpath: str) -> Optional[bytes]:
        try:
            obj = self._client.get_object(Bucket=self.bucket,
                                          Key=self._key(relpath))
        except Exception as exc:  # botocore ClientError et al.
            if "NoSuchKey" in type(exc).__name__ or "404" in str(exc):
                return None
            raise RegistryError(f"s3 get {relpath} failed: {exc}") from exc
        return obj["Body"].read(_MAX_TARBALL_BYTES + 1)

    def write(self, relpath: str, data: bytes) -> None:
        self._client.put_object(Bucket=self.bucket,
                                Key=self._key(relpath), Body=data)

    @property
    def describe(self) -> str:
        return f"s3://{self.bucket}/{self.prefix}".rstrip("/")


def open_transport(registry_url: str) -> RegistryTransport:
    url = (registry_url or "").strip()
    if not url:
        raise RegistryError("no registry URL configured")
    if url.startswith(("https://", "http://")):
        return HttpTransport(url)
    if url.startswith("s3://"):
        return S3Transport(url)
    if url.startswith("file://"):
        parsed = urllib.parse.urlparse(url)
        path = urllib.parse.unquote(parsed.path)
        if parsed.netloc and parsed.netloc not in ("", "localhost"):
            path = f"//{parsed.netloc}{path}"
        return LocalTransport(Path(path))
    if "://" in url:
        raise RegistryError(f"unsupported registry URL scheme: {url!r}")
    return LocalTransport(Path(url).expanduser())


def configured_registry(manifest_data: Optional[dict],
                        override: Optional[str] = None) -> str:
    """--registry flag > $LATERALUS_REGISTRY > [registry] url > default."""
    if override:
        return override
    env = os.environ.get("LATERALUS_REGISTRY")
    if env:
        return env
    if manifest_data:
        registry = manifest_data.get("registry", {})
        if isinstance(registry, dict) and registry.get("url"):
            return str(registry["url"])
    return DEFAULT_REGISTRY


def load_manifest_data(project_dir: Path) -> dict:
    path = Path(project_dir) / MANIFEST_FILE
    if not path.is_file():
        return {}
    return parse_toml(path.read_text(encoding="utf-8"))


# --- Publish -----------------------------------------------------------

@dataclass
class PublishResult:
    name: str
    version: str
    tarball: str          # registry-relative path
    sha256: str
    size: int
    files: list[str] = field(default_factory=list)
    registry: str = ""
    dry_run: bool = False
    already_published: bool = False


def publish(project_dir: Path, registry_url: Optional[str] = None,
            dry_run: bool = False,
            out: Optional[Path] = None) -> PublishResult:
    """Pack ``project_dir`` and publish it to the registry.

    With ``dry_run`` nothing is written anywhere (the tarball is still
    packed in memory so the reported digest/size are real).  With
    ``out`` the tarball bytes are also written to that local file.
    """
    project_dir = Path(project_dir)
    manifest_path = project_dir / MANIFEST_FILE
    if not manifest_path.is_file():
        raise RegistryError(
            f"no {MANIFEST_FILE} in {project_dir} — run 'lateralus init' first")
    manifest = ProjectManifest.from_file(manifest_path)
    validate_package_name(manifest.name)
    validate_version(manifest.version)
    manifest_data = load_manifest_data(project_dir)

    blob, files = pack_project(project_dir, manifest, manifest_data)
    digest = sha256_hex(blob)
    tarball_rel = (f"packages/{manifest.name}/"
                   f"{manifest.name}-{manifest.version}.tar.gz")
    url = configured_registry(manifest_data, registry_url)
    result = PublishResult(
        name=manifest.name, version=manifest.version, tarball=tarball_rel,
        sha256=digest, size=len(blob), files=files,
        registry=url, dry_run=dry_run)

    if out is not None and not dry_run:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_bytes(blob)
    if dry_run:
        return result

    transport = open_transport(url)
    raw_index = transport.read(INDEX_FILE)
    index = parse_index(raw_index) if raw_index is not None else empty_index()

    existing = index_entry(index, manifest.name, manifest.version)
    if existing is not None:
        if existing.get("sha256") == digest:
            result.already_published = True
            return result
        raise RegistryError(
            f"{manifest.name}@{manifest.version} is already published with "
            f"sha256 {existing.get('sha256')}; refusing to overwrite it "
            f"with {digest}. Bump the version in {MANIFEST_FILE} — "
            "published versions are immutable so existing pins keep working.")

    entry = {
        "tarball": tarball_rel,
        "sha256": digest,
        "size": len(blob),
        "manifest": {
            "name": manifest.name,
            "version": manifest.version,
            "description": manifest.description,
            "license": manifest.license,
            "main": manifest.main,
            "dependencies": {
                name: dep.version
                for name, dep in sorted(manifest.dependencies.items())
            },
        },
    }
    # Tarball first, index last: readers must never see an index entry
    # pointing at a tarball that is not there yet.
    transport.write(tarball_rel, blob)
    transport.write(tarball_rel + ".sha256",
                    f"{digest}  {Path(tarball_rel).name}\n".encode("utf-8"))
    packages = index.setdefault("packages", {})
    versions = packages.setdefault(manifest.name, {}).setdefault("versions", {})
    versions[manifest.version] = entry
    transport.write(INDEX_FILE, dump_index(index))
    return result


# --- Add ---------------------------------------------------------------

@dataclass
class AddResult:
    name: str
    version: str
    sha256: str
    vendor_path: Path
    registry: str = ""


def _safe_unpack(blob: bytes, dest: Path, expected_prefix: str) -> None:
    """Unpack a package tarball into ``dest``, rejecting anything unsafe.

    Rejects absolute paths, ``..`` traversal, symlinks/hardlinks,
    device/fifo entries, entries outside the ``<name>-<version>/``
    prefix, and archives over the member/size caps.  Extraction is
    manual (no ``tarfile.extractall``) so no member can write outside
    ``dest`` even if a future Python changes extractall defaults.
    """
    total = 0
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        members = tar.getmembers()
        if len(members) > _MAX_MEMBERS:
            raise RegistryError(f"tarball has {len(members)} members "
                                f"(limit {_MAX_MEMBERS})")
        for member in members:
            name = member.name
            if member.issym() or member.islnk():
                raise RegistryError(f"tarball contains a link: {name!r}")
            if not (member.isfile() or member.isdir()):
                raise RegistryError(f"tarball contains a non-file entry: {name!r}")
            pure = PurePosixPath(name)
            if pure.is_absolute() or ".." in pure.parts:
                raise RegistryError(f"tarball entry escapes package: {name!r}")
            if not name.startswith(expected_prefix + "/"):
                raise RegistryError(
                    f"tarball entry {name!r} is outside {expected_prefix}/")
            rel = name[len(expected_prefix) + 1:]
            if not rel:
                continue
            target = dest.joinpath(*PurePosixPath(rel).parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            total += member.size
            if total > _MAX_UNPACKED_BYTES:
                raise RegistryError("tarball unpacks to more than "
                                    f"{_MAX_UNPACKED_BYTES} bytes")
            source = tar.extractfile(member)
            if source is None:
                raise RegistryError(f"cannot read tarball entry {name!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read())
            if member.mode & 0o111:
                target.chmod(0o755)


def add_package(spec: str, project_dir: Path,
                registry_url: Optional[str] = None,
                version_spec: Optional[str] = None,
                vendor_dir: str = VENDOR_DIR,
                expected_sha256: Optional[str] = None,
                force: bool = False) -> AddResult:
    """Fetch ``spec`` from the registry and unpack it into ``vendor/``.

    The tarball digest is verified against the index (and against
    ``expected_sha256`` when given) before anything is unpacked, and
    the verified digest is pinned in ``lateralus-lock.json``.
    """
    project_dir = Path(project_dir)
    name, spec_from_name = parse_package_spec(spec)
    spec_wanted = version_spec or spec_from_name
    manifest_data = load_manifest_data(project_dir)
    url = configured_registry(manifest_data, registry_url)
    transport = open_transport(url)

    raw_index = transport.read(INDEX_FILE)
    if raw_index is None:
        raise RegistryError(f"no {INDEX_FILE} at {transport.describe} — "
                            "is that a Lateralus registry?")
    index = parse_index(raw_index)
    version, entry = resolve_version(index, name, spec_wanted)

    digest = str(entry.get("sha256", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise RegistryError(
            f"index entry for {name}@{version} has no valid sha256 pin")
    if expected_sha256 and expected_sha256.lower() != digest:
        raise RegistryError(
            f"sha256 pin mismatch for {name}@{version}: index says "
            f"{digest}, --sha256 says {expected_sha256.lower()}")

    lock_path = project_dir / LOCK_FILE
    lock = LockFile.from_file(lock_path)
    locked = lock.entries.get(name)
    if (locked is not None and not force
            and locked.integrity not in ("", f"sha256-{digest}")):
        raise RegistryError(
            f"{name} is locked to {locked.integrity} in {LOCK_FILE}; "
            f"the registry now resolves it to sha256-{digest}. "
            "Re-run with --force to accept the new pin.")

    tarball_rel = str(entry.get("tarball")
                      or f"packages/{name}/{name}-{version}.tar.gz")
    blob = transport.read(tarball_rel)
    if blob is None:
        raise RegistryError(
            f"index lists {name}@{version} but {tarball_rel} is missing "
            f"from {transport.describe}")
    actual = sha256_hex(blob)
    if actual != digest:
        raise RegistryError(
            f"sha256 mismatch for {name}@{version}: index pin is "
            f"{digest}, downloaded tarball hashes to {actual}. "
            "Refusing to unpack.")

    vendor_root = project_dir / vendor_dir
    vendor_root.mkdir(parents=True, exist_ok=True)
    dest = vendor_root / name
    # Unpack beside the destination, then swap, so a failed unpack
    # never leaves a half-written vendor/<name> behind.
    staging = Path(tempfile.mkdtemp(dir=str(vendor_root), prefix=f".{name}-"))
    try:
        _safe_unpack(blob, staging, f"{name}-{version}")
        (staging / PACKAGE_META_FILE).write_text(
            json.dumps({
                "name": name, "version": version, "sha256": digest,
                "registry": transport.describe, "tarball": tarball_rel,
            }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if dest.exists():
            shutil.rmtree(dest)
        os.replace(staging, dest)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    lock.entries[name] = LockEntry(
        name=name, version=version,
        resolved=f"{transport.describe}/{tarball_rel}",
        integrity=f"sha256-{digest}",
        dependencies=dict(entry.get("manifest", {}).get("dependencies", {})),
    )
    lock.save(lock_path)

    # Record the dependency in lateralus.toml when there is one, so
    # `lateralus add` keeps its old meaning as well as vendoring.
    manifest_path = project_dir / MANIFEST_FILE
    if manifest_path.is_file():
        from .package_manager import Dependency
        manifest = ProjectManifest.from_file(manifest_path)
        manifest.dependencies[name] = Dependency(name=name, version=version)
        manifest.save(manifest_path)

    return AddResult(name=name, version=version, sha256=digest,
                     vendor_path=dest, registry=transport.describe)
