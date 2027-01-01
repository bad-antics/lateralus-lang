"""
Tests for the static package registry (package-registry-mvp).

Everything runs against a local directory / file:// registry in a
tmp dir — no network, no real upload.
"""
import hashlib
import io
import json
import os
import tarfile
import time

import pytest

from lateralus_lang.registry import (
    RegistryError,
    add_package,
    pack_project,
    parse_index,
    parse_package_spec,
    publish,
    resolve_version,
)
from lateralus_lang.package_manager import ProjectManifest


def make_project(root, name="math-ext", version="1.2.0", body="fn answer() { return 42 }"):
    proj = root / name
    (proj / "src").mkdir(parents=True)
    (proj / "lateralus.toml").write_text(
        f'[package]\nname = "{name}"\nversion = "{version}"\n'
        f'description = "test package"\nlicense = "MIT"\n'
        f'main = "src/main.ltl"\n')
    (proj / "src" / "main.ltl").write_text(body + "\n")
    (proj / "README.md").write_text(f"# {name}\n")
    return proj


def make_consumer(root):
    consumer = root / "consumer"
    consumer.mkdir()
    (consumer / "lateralus.toml").write_text(
        '[package]\nname = "consumer"\nversion = "0.1.0"\n')
    return consumer


class TestPublishAddRoundTrip:
    def test_round_trip_file_registry(self, tmp_path):
        proj = make_project(tmp_path)
        registry = tmp_path / "registry"
        result = publish(proj, registry_url=f"file://{registry}")

        index = parse_index((registry / "index.json").read_bytes())
        entry = index["packages"]["math-ext"]["versions"]["1.2.0"]
        tarball = registry / entry["tarball"]
        assert tarball.is_file()
        assert entry["sha256"] == result.sha256
        assert entry["sha256"] == hashlib.sha256(tarball.read_bytes()).hexdigest()
        assert (registry / (entry["tarball"] + ".sha256")).is_file()

        consumer = make_consumer(tmp_path)
        added = add_package("math-ext", consumer,
                            registry_url=f"file://{registry}")
        assert added.version == "1.2.0"
        assert added.sha256 == result.sha256
        vendored = consumer / "vendor" / "math-ext"
        assert (vendored / "src" / "main.ltl").read_text().strip().endswith("42 }")
        meta = json.loads((vendored / ".lateralus-package.json").read_text())
        assert meta["sha256"] == result.sha256
        lock = json.loads((consumer / "lateralus-lock.json").read_text())
        assert lock["entries"]["math-ext"]["integrity"] == f"sha256-{result.sha256}"
        assert "math-ext" in (consumer / "lateralus.toml").read_text()

    def test_registry_url_from_manifest(self, tmp_path):
        proj = make_project(tmp_path)
        registry = tmp_path / "registry"
        with open(proj / "lateralus.toml", "a") as fh:
            fh.write(f'\n[registry]\nurl = "file://{registry}"\n')
        result = publish(proj)
        assert result.registry == f"file://{registry}"
        assert (registry / "index.json").is_file()

    def test_plain_path_registry(self, tmp_path):
        proj = make_project(tmp_path)
        publish(proj, registry_url=str(tmp_path / "registry"))
        consumer = make_consumer(tmp_path)
        added = add_package("math-ext@1.2.0", consumer,
                            registry_url=str(tmp_path / "registry"))
        assert added.version == "1.2.0"


class TestReproduciblePinning:
    def test_pack_is_reproducible_after_touch(self, tmp_path):
        proj = make_project(tmp_path)
        manifest = ProjectManifest.from_file(proj / "lateralus.toml")
        first, files = pack_project(proj, manifest)
        later = time.time() + 3600
        for rel in files:
            os.utime(proj / rel, (later, later))
        second, _ = pack_project(proj, manifest)
        assert first == second

    def test_excluded_dirs_not_packed(self, tmp_path):
        proj = make_project(tmp_path)
        (proj / "vendor" / "dep").mkdir(parents=True)
        (proj / "vendor" / "dep" / "x.ltl").write_text("fn x() {}")
        (proj / ".git").mkdir()
        (proj / ".git" / "config").write_text("secret")
        manifest = ProjectManifest.from_file(proj / "lateralus.toml")
        _, files = pack_project(proj, manifest)
        assert not any(f.startswith(("vendor/", ".git/")) for f in files)
        assert "lateralus.toml" in files and "src/main.ltl" in files

    def test_republish_identical_is_noop(self, tmp_path):
        proj = make_project(tmp_path)
        registry = str(tmp_path / "registry")
        publish(proj, registry_url=registry)
        again = publish(proj, registry_url=registry)
        assert again.already_published

    def test_republish_changed_bytes_refused(self, tmp_path):
        proj = make_project(tmp_path)
        registry = str(tmp_path / "registry")
        publish(proj, registry_url=registry)
        (proj / "src" / "main.ltl").write_text("fn answer() { return 43 }\n")
        with pytest.raises(RegistryError, match="immutable"):
            publish(proj, registry_url=registry)

    def test_dry_run_writes_nothing(self, tmp_path):
        proj = make_project(tmp_path)
        registry = tmp_path / "registry"
        result = publish(proj, registry_url=str(registry), dry_run=True)
        assert result.dry_run and len(result.sha256) == 64
        assert not registry.exists()

    def test_tampered_tarball_refused(self, tmp_path):
        proj = make_project(tmp_path)
        registry = tmp_path / "registry"
        publish(proj, registry_url=str(registry))
        tarball = registry / "packages/math-ext/math-ext-1.2.0.tar.gz"
        tarball.write_bytes(tarball.read_bytes() + b"tamper")
        consumer = make_consumer(tmp_path)
        with pytest.raises(RegistryError, match="sha256 mismatch"):
            add_package("math-ext", consumer, registry_url=str(registry))
        assert not (consumer / "vendor" / "math-ext").exists()

    def test_expected_sha256_pin(self, tmp_path):
        proj = make_project(tmp_path)
        registry = str(tmp_path / "registry")
        result = publish(proj, registry_url=registry)
        consumer = make_consumer(tmp_path)
        with pytest.raises(RegistryError, match="pin mismatch"):
            add_package("math-ext", consumer, registry_url=registry,
                        expected_sha256="0" * 64)
        added = add_package("math-ext", consumer, registry_url=registry,
                            expected_sha256=result.sha256)
        assert added.sha256 == result.sha256

    def test_locked_pin_change_needs_force(self, tmp_path):
        proj = make_project(tmp_path)
        registry = tmp_path / "registry"
        publish(proj, registry_url=str(registry))
        consumer = make_consumer(tmp_path)
        add_package("math-ext", consumer, registry_url=str(registry))
        # Simulate a registry that now serves different bytes for a
        # newer version: lock pin differs from the resolved pin.
        make_project(tmp_path / "v2", version="1.3.0",
                     body="fn answer() { return 44 }")
        publish(tmp_path / "v2" / "math-ext", registry_url=str(registry))
        with pytest.raises(RegistryError, match="--force"):
            add_package("math-ext", consumer, registry_url=str(registry))
        added = add_package("math-ext", consumer, registry_url=str(registry),
                            force=True)
        assert added.version == "1.3.0"


class TestResolution:
    def _index(self):
        versions = {v: {"tarball": f"packages/p/p-{v}.tar.gz",
                        "sha256": "a" * 64, "size": 1, "manifest": {}}
                    for v in ("1.0.0", "1.2.0", "2.0.0", "2.1.0-beta")}
        return {"format": 1, "packages": {"p": {"versions": versions}}}

    def test_highest_satisfying(self):
        index = self._index()
        assert resolve_version(index, "p", "*")[0] == "2.0.0"  # not the beta
        assert resolve_version(index, "p", "^1.0")[0] == "1.2.0"
        assert resolve_version(index, "p", "~1.0.0")[0] == "1.0.0"
        assert resolve_version(index, "p", ">=1.0,<2.0")[0] == "1.2.0"
        assert resolve_version(index, "p", "2.1.0-beta")[0] == "2.1.0-beta"

    def test_unknown_package_and_spec(self):
        index = self._index()
        with pytest.raises(RegistryError, match="not found"):
            resolve_version(index, "nope", "*")
        with pytest.raises(RegistryError, match="no version"):
            resolve_version(index, "p", "^3.0")

    def test_parse_package_spec(self):
        assert parse_package_spec("math-ext") == ("math-ext", "*")
        assert parse_package_spec("math-ext@^1.0") == ("math-ext", "^1.0")
        with pytest.raises(RegistryError, match="invalid package name"):
            parse_package_spec("../evil")
        with pytest.raises(RegistryError, match="invalid package name"):
            parse_package_spec("Math-Ext")


class TestSafeUnpack:
    def _registry_with_evil_tarball(self, tmp_path, member_name, link=None):
        registry = tmp_path / "registry"
        tarball_rel = "packages/evil/evil-1.0.0.tar.gz"
        tarball = registry / tarball_rel
        tarball.parent.mkdir(parents=True)
        buf = io.BytesIO()
        import gzip
        with tarfile.open(fileobj=buf, mode="w") as tar:
            info = tarfile.TarInfo(name=member_name)
            if link:
                info.type = tarfile.SYMTYPE
                info.linkname = link
                tar.addfile(info)
            else:
                data = b"pwned"
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        blob = gzip.compress(buf.getvalue(), mtime=0)
        tarball.write_bytes(blob)
        index = {"format": 1, "packages": {"evil": {"versions": {"1.0.0": {
            "tarball": tarball_rel,
            "sha256": hashlib.sha256(blob).hexdigest(),
            "size": len(blob), "manifest": {}}}}}}
        (registry / "index.json").write_text(json.dumps(index))
        return registry

    def test_traversal_refused(self, tmp_path):
        registry = self._registry_with_evil_tarball(
            tmp_path, "evil-1.0.0/../../escape.txt")
        consumer = make_consumer(tmp_path)
        with pytest.raises(RegistryError, match="escapes|outside"):
            add_package("evil", consumer, registry_url=str(registry))
        assert not (tmp_path / "escape.txt").exists()

    def test_symlink_refused(self, tmp_path):
        registry = self._registry_with_evil_tarball(
            tmp_path, "evil-1.0.0/link", link="/etc/passwd")
        consumer = make_consumer(tmp_path)
        with pytest.raises(RegistryError, match="link"):
            add_package("evil", consumer, registry_url=str(registry))

    def test_missing_index_and_bad_name_on_publish(self, tmp_path):
        consumer = make_consumer(tmp_path)
        with pytest.raises(RegistryError, match="no index.json"):
            add_package("math-ext", consumer,
                        registry_url=str(tmp_path / "empty"))
        proj = make_project(tmp_path, name="Bad_Name")
        with pytest.raises(RegistryError, match="invalid package name"):
            publish(proj, registry_url=str(tmp_path / "registry"))
