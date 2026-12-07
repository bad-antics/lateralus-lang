"""End-to-end tests for the static package registry ([bounty] package-registry-mvp).

Covers the local round-trip (publish -> add), semver resolution,
determinism, digest/tamper rejection, tarball traversal rejection,
HTTP publish/fetch via tools/registry/serve.py, and index rebuilds.
"""
import hashlib
import io
import json
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVE_PY = PROJECT_ROOT / "tools" / "registry" / "serve.py"
BUILD_INDEX_PY = PROJECT_ROOT / "tools" / "registry" / "build_index.py"

MANIFEST = """[package]
name = "{name}"
version = "{version}"
description = "test package"
author = "test"
license = "MIT"
main = "main.ltl"
lateralus-version = ">=1.7.0"
"""


def run_cli(*argv, cwd):
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", *argv],
        text=True, capture_output=True, cwd=str(cwd), timeout=120)


def make_package(path: Path, name="hello", version="0.1.0", extra=""):
    path.mkdir(parents=True, exist_ok=True)
    (path / "lateralus.toml").write_text(
        MANIFEST.format(name=name, version=version))
    (path / "main.ltl").write_text(
        'fn main() {\n    println("hello, world!")\n}\n' + extra)
    src = path / "src"
    src.mkdir(exist_ok=True)
    (src / "hello.ltl").write_text(
        'pub fn greet(name: str) -> str {\n'
        '    return "hello, " + name + "!"\n}\n')
    return path


def publish(pkg: Path, registry: Path, extra_args=()):
    return run_cli("publish", "--registry-path", str(registry), *extra_args,
                   cwd=pkg)


def add(consumer: Path, package: str, registry: Path = None, extra_args=()):
    args = ["add", package]
    if registry is not None:
        args += ["--registry-path", str(registry)]
    args += list(extra_args)
    return run_cli(*args, cwd=consumer)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# --- local round-trip ------------------------------------------------------

def test_publish_and_add_local_roundtrip(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    proc = publish(pkg, registry)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Published hello@0.1.0" in proc.stdout
    index = json.loads((registry / "index.json").read_text())
    entry = index["packages"]["hello"]["versions"]["0.1.0"]
    assert entry["digest"].startswith("sha256:")
    assert "main.ltl" in entry["files"]  # root-level .ltl is included
    assert "src/hello.ltl" in entry["files"]
    tarball = registry / entry["tarball"]
    assert tarball.is_file()
    assert hashlib.sha256(tarball.read_bytes()).hexdigest() == \
        entry["digest"][len("sha256:"):]

    consumer = make_package(tmp_path / "consumer", name="consumer")
    proc = add(consumer, "hello", registry)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Added hello@0.1.0" in proc.stdout
    vendor = consumer / "vendor" / "hello-0.1.0"
    assert (vendor / "main.ltl").is_file()
    assert (vendor / "src" / "hello.ltl").is_file()
    manifest = (consumer / "lateralus.toml").read_text()
    assert 'hello = "=0.1.0"' in manifest
    lock = json.loads((consumer / "lateralus-lock.json").read_text())
    assert lock["entries"]["hello"]["version"] == "0.1.0"
    assert lock["entries"]["hello"]["integrity"] == entry["digest"]
    # The fetched package actually runs.
    proc = run_cli("run", str(vendor / "main.ltl"), cwd=consumer)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_publish_dry_run_writes_nothing(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    proc = publish(pkg, registry, extra_args=("--dry-run",))
    assert proc.returncode == 0
    assert "Would publish hello@0.1.0" in proc.stdout
    assert not registry.exists()


def test_republish_unchanged_then_conflict(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    assert publish(pkg, registry).returncode == 0
    proc = publish(pkg, registry)
    assert proc.returncode == 0
    assert "already published (identical digest)" in proc.stdout
    (pkg / "main.ltl").write_text('fn main() {\n    println("changed")\n}\n')
    proc = publish(pkg, registry)
    assert proc.returncode == 1
    assert "already published with a different digest" in proc.stderr


def test_semver_resolution(tmp_path):
    registry = tmp_path / "registry"
    for version in ("0.1.0", "0.2.0", "1.0.0"):
        pkg = make_package(tmp_path / f"hello-{version}", version=version)
        assert publish(pkg, registry).returncode == 0
    consumer = make_package(tmp_path / "consumer", name="consumer")
    proc = add(consumer, "hello@^0.1.0", registry)
    assert proc.returncode == 0, proc.stderr
    assert "Added hello@0.1.0" in proc.stdout
    consumer2 = make_package(tmp_path / "consumer2", name="consumer2")
    proc = add(consumer2, "hello", registry)
    assert "Added hello@1.0.0" in proc.stdout
    consumer3 = make_package(tmp_path / "consumer3", name="consumer3")
    proc = add(consumer3, "hello@~0.2.0", registry)
    assert "Added hello@0.2.0" in proc.stdout
    consumer4 = make_package(tmp_path / "consumer4", name="consumer4")
    proc = add(consumer4, "hello@=9.9.9", registry)
    assert proc.returncode == 1
    assert "no version of hello matches" in proc.stderr


def test_add_missing_package(tmp_path):
    consumer = make_package(tmp_path / "consumer", name="consumer")
    registry = tmp_path / "registry"
    proc = add(consumer, "nope", registry)
    assert proc.returncode == 1
    assert "package not found" in proc.stderr
    assert "nope" not in (consumer / "lateralus.toml").read_text()


def test_manifest_registry_table_is_used(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    assert publish(pkg, registry).returncode == 0
    consumer = make_package(tmp_path / "consumer", name="consumer")
    manifest = consumer / "lateralus.toml"
    manifest.write_text(manifest.read_text()
                        + f'\n[registry]\npath = "{registry}"\n')
    proc = run_cli("add", "hello", cwd=consumer)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Added hello@0.1.0" in proc.stdout


# --- tarball safety ----------------------------------------------------------

def test_tarball_deterministic():
    from lateralus_lang.registry import build_tarball
    pkg = make_package(Path("/tmp/registry-det-pkg"))
    files = ["lateralus.toml", "main.ltl", "src/hello.ltl"]
    assert build_tarball(pkg, files) == build_tarball(pkg, files)


def test_safe_extract_rejects_traversal_and_links(tmp_path):
    from lateralus_lang.registry import RegistryError, safe_extract

    def craft(members):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            for name, data in members:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
        return buf.getvalue()

    dest = tmp_path / "vendor"
    dest.mkdir()
    with pytest.raises(RegistryError, match="escapes"):
        safe_extract(craft([("../evil.ltl", b"evil")]), dest)
    with pytest.raises(RegistryError, match="escapes"):
        safe_extract(craft([("/abs/evil.ltl", b"evil")]), dest)
    assert not (tmp_path / "evil.ltl").exists()
    # Symlinks are refused even when the target looks innocent.
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        info = tarfile.TarInfo("link.ltl")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        tf.addfile(info)
    with pytest.raises(RegistryError, match="link"):
        safe_extract(buf.getvalue(), dest)
    # A well-formed tarball extracts fine.
    out = safe_extract(craft([("main.ltl", b"ok")]), dest)
    assert out == ["main.ltl"]
    assert (dest / "main.ltl").read_bytes() == b"ok"


def test_tampered_tarball_refused(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    assert publish(pkg, registry).returncode == 0
    tarball = registry / "packages" / "hello" / "hello-0.1.0.tar.gz"
    raw = bytearray(tarball.read_bytes())
    raw[-10] ^= 0xFF
    tarball.write_bytes(bytes(raw))
    consumer = make_package(tmp_path / "consumer", name="consumer")
    proc = add(consumer, "hello", registry)
    assert proc.returncode == 1
    assert "digest mismatch" in proc.stderr
    assert not (consumer / "vendor").exists()
    assert "hello" not in (consumer / "lateralus.toml").read_text()


def test_malicious_tarball_with_matching_digest_refused(tmp_path):
    # Attacker controls both tarball and index entry (digest matches),
    # so the only defence left is safe extraction.
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    assert publish(pkg, registry).returncode == 0
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        info = tarfile.TarInfo("../evil.ltl")
        info.size = 4
        tf.addfile(info, io.BytesIO(b"evil"))
    evil = buf.getvalue()
    tarball = registry / "packages" / "hello" / "hello-0.1.0.tar.gz"
    tarball.write_bytes(evil)
    index_path = registry / "index.json"
    index = json.loads(index_path.read_text())
    entry = index["packages"]["hello"]["versions"]["0.1.0"]
    entry["digest"] = "sha256:" + hashlib.sha256(evil).hexdigest()
    entry["size"] = len(evil)
    index_path.write_text(json.dumps(index, indent=2))
    consumer = make_package(tmp_path / "consumer", name="consumer")
    proc = add(consumer, "hello", registry)
    assert proc.returncode == 1
    assert "escapes" in proc.stderr
    assert not (tmp_path / "evil.ltl").exists()
    assert not (consumer / "evil.ltl").exists()


# --- HTTP ----------------------------------------------------------------------

def test_http_publish_and_add(tmp_path):
    registry = tmp_path / "registry"
    registry.mkdir()
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, str(SERVE_PY), "--dir", str(registry),
         "--port", str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(base + "/index.json",
                                           timeout=2) as resp:
                    if resp.status in (200, 404):
                        break
            except Exception:
                time.sleep(0.2)
        pkg = make_package(tmp_path / "hello-pkg")
        proc = run_cli("publish", "--registry-url", base, cwd=pkg)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "Published hello@0.1.0" in proc.stdout
        consumer = make_package(tmp_path / "consumer", name="consumer")
        proc = run_cli("add", "hello", "--registry-url", base, cwd=consumer)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert (consumer / "vendor" / "hello-0.1.0" / "main.ltl").is_file()
    finally:
        server.terminate()
        server.wait(timeout=10)


# --- index rebuild ---------------------------------------------------------------

def test_build_index_rebuilds(tmp_path):
    pkg = make_package(tmp_path / "hello-pkg")
    registry = tmp_path / "registry"
    assert publish(pkg, registry).returncode == 0
    (registry / "index.json").unlink()
    proc = subprocess.run(
        [sys.executable, str(BUILD_INDEX_PY), "--dir", str(registry)],
        text=True, capture_output=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    index = json.loads((registry / "index.json").read_text())
    entry = index["packages"]["hello"]["versions"]["0.1.0"]
    assert entry["digest"].startswith("sha256:")
    assert entry["tarball"] == "packages/hello/hello-0.1.0.tar.gz"
    # The rebuilt registry still serves a clean add.
    consumer = make_package(tmp_path / "consumer", name="consumer")
    proc = add(consumer, "hello", registry)
    assert proc.returncode == 0, proc.stderr
