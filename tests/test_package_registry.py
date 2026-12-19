"""
Tests for LATERALUS Static Package Registry & Dependency Resolution (Bounty: package-registry-mvp).
"""

import hashlib
import json
import shutil
from pathlib import Path

from lateralus_lang.package_manager import (
    DependencyResolver,
    LockFile,
    LOCK_FILE,
    MANIFEST_FILE,
    PackageBundle,
    ProjectManifest,
    VENDOR_DIR,
    scaffold_project,
)


def _create_pkg(base_dir: Path, name: str, version: str = "0.1.0", desc: str = "") -> Path:
    pkg_dir = scaffold_project(name, base_dir)
    manifest = ProjectManifest.from_file(pkg_dir / MANIFEST_FILE)
    manifest.version = version
    manifest.description = desc
    manifest.save(pkg_dir / MANIFEST_FILE)
    return pkg_dir


class TestPackageBundle:
    def test_deterministic_tarball_build(self, tmp_path: Path):
        pkg_dir = _create_pkg(tmp_path, "my_lib", "1.0.0", "My awesome lib")
        (pkg_dir / "src" / "core.ltl").write_text("let x = 42\n", encoding="utf-8")

        tar1 = tmp_path / "pkg1.tar.gz"
        tar2 = tmp_path / "pkg2.tar.gz"

        bundle = PackageBundle.from_project_dir(pkg_dir)
        _, hash1, _ = bundle.build_tarball(pkg_dir, tar1)
        _, hash2, _ = bundle.build_tarball(pkg_dir, tar2)

        assert hash1 == hash2
        assert tar1.read_bytes() == tar2.read_bytes()
        assert hash1 == f"sha256-{hashlib.sha256(tar1.read_bytes()).hexdigest()}"

    def test_publish_to_local_registry(self, tmp_path: Path):
        registry_dir = tmp_path / "registry"
        registry_dir.mkdir(parents=True, exist_ok=True)
        (registry_dir / "index.json").write_text(
            json.dumps({"name": "test-registry", "version": "1.0.0", "packages": {}}),
            encoding="utf-8",
        )

        pkg_dir = _create_pkg(tmp_path, "math_utils", "0.2.1", "Math utilities")

        bundle = PackageBundle.from_project_dir(pkg_dir)
        res = bundle.publish(
            project_dir=pkg_dir,
            registry=str(registry_dir),
            dry_run=False,
        )

        assert res["status"] == "published"
        assert res["package"]["version"] == "0.2.1"
        assert res["package"]["sha256"].startswith("sha256-")

        # Verify index was updated
        index = json.loads((registry_dir / "index.json").read_text(encoding="utf-8"))
        assert "math_utils" in index["packages"]
        assert "0.2.1" in index["packages"]["math_utils"]["versions"]
        v_entry = index["packages"]["math_utils"]["versions"]["0.2.1"]
        assert v_entry["sha256"] == res["package"]["sha256"]

        # Verify tarball file was copied
        tarball_file = registry_dir / "packages" / "math_utils" / "0.2.1" / "math_utils-0.2.1.tar.gz"
        assert tarball_file.exists()


class TestRegistryResolutionAndAdd:
    def _setup_registry_with_pkg(self, registry_dir: Path, base_dir: Path, name: str, version: str):
        registry_dir.mkdir(parents=True, exist_ok=True)
        idx_path = registry_dir / "index.json"
        if not idx_path.exists():
            idx_path.write_text(json.dumps({"packages": {}}), encoding="utf-8")

        pkg_src = _create_pkg(base_dir, name, version, f"Package {name}")
        (pkg_src / "src" / "lib.ltl").write_text(f"fn get_{name}() -> int {{ return 100; }}\n", encoding="utf-8")
        bundle = PackageBundle.from_project_dir(pkg_src)
        bundle.publish(pkg_src, str(registry_dir))

    def test_resolve_from_registry(self, tmp_path: Path):
        reg = tmp_path / "reg"
        self._setup_registry_with_pkg(reg, tmp_path, "crypt_pkg", "1.2.0")

        app_dir = _create_pkg(tmp_path, "app", "0.1.0")

        resolver = DependencyResolver(app_dir, registry=str(reg))
        entry = resolver.resolve_from_registry("crypt_pkg", "^1.0.0")

        assert entry.name == "crypt_pkg"
        assert entry.version == "1.2.0"
        assert entry.integrity.startswith("sha256-")

    def test_unpack_to_vendor_and_integrity_verification(self, tmp_path: Path):
        reg = tmp_path / "reg"
        self._setup_registry_with_pkg(reg, tmp_path, "logger_pkg", "0.5.0")

        app_dir = _create_pkg(tmp_path, "app", "0.1.0")

        resolver = DependencyResolver(app_dir, registry=str(reg))
        entry = resolver.resolve_from_registry("logger_pkg", "0.5.0")

        # Unpack to vendor
        vendor_dest = resolver.unpack_package(entry, app_dir / VENDOR_DIR)
        assert vendor_dest.exists()
        assert (vendor_dest / "src" / "lib.ltl").exists()

        # Test negative: corrupted tarball
        corrupted_entry = entry
        corrupted_entry.integrity = "sha256-0000000000000000000000000000000000000000000000000000000000000000"
        try:
            resolver.unpack_package(corrupted_entry, app_dir / VENDOR_DIR)
            assert False, "Should have raised ValueError on hash mismatch!"
        except ValueError as e:
            assert "Integrity check failed" in str(e)

    def test_add_package_full_flow(self, tmp_path: Path):
        reg = tmp_path / "reg"
        self._setup_registry_with_pkg(reg, tmp_path, "net_pkg", "2.0.1")

        app_dir = _create_pkg(tmp_path, "my_app", "0.1.0")

        resolver = DependencyResolver(app_dir, registry=str(reg))
        lock_entry = resolver.add_package("net_pkg", "^2.0.0", is_dev=False)

        assert lock_entry.name == "net_pkg"
        assert lock_entry.version == "2.0.1"

        # Verify manifest updated
        manifest = ProjectManifest.from_file(app_dir / MANIFEST_FILE)
        assert "net_pkg" in manifest.dependencies
        assert manifest.dependencies["net_pkg"].version in ("2.0.1", "^2.0.0")

        # Verify lockfile updated
        lock = LockFile.from_file(app_dir / LOCK_FILE)
        assert "net_pkg" in lock.packages
        assert lock.packages["net_pkg"].integrity == lock_entry.integrity

        # Verify vendor directory unpacked
        assert (app_dir / "vendor" / "net_pkg" / "src" / "lib.ltl").exists()
