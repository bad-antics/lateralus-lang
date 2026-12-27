"""Tests for the static package registry (lateralus_lang.registry).

Covers the package-registry-mvp bounty surface:
  * reproducible tarballs (same tree → same bytes → same SHA-256)
  * publish into a local static registry (index.json + packages/)
  * immutable releases (re-publish refused without force)
  * version resolution against index.json
  * add: fetch + verify + unpack into vendor/ + lockfile pinning
  * integrity failures: tampered tarball, swapped tarball vs lock pin
  * path-traversal refusal on unpack
"""
import json
import sys
import tarfile
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lateralus_lang import registry as reg
from lateralus_lang.package_manager import (
    LOCK_FILE, LockFile, ProjectManifest, scaffold_project,
)


def _make_project(root: Path, name: str = "demo", version: str = "0.1.0"):
    proj = scaffold_project(name, root)
    manifest = ProjectManifest.from_file(proj / "lateralus.toml")
    manifest.version = version
    manifest.save(proj / "lateralus.toml")
    return proj


class TestReproducibleTarball(unittest.TestCase):
    def test_same_tree_same_bytes(self):
        with TemporaryDirectory() as td:
            proj = _make_project(Path(td))
            from lateralus_lang.package_manager import PackageBundle
            manifest = ProjectManifest.from_file(proj / "lateralus.toml")
            bundle = PackageBundle.create(proj, manifest)
            a = reg.build_tarball(proj, bundle.files)
            b = reg.build_tarball(proj, bundle.files)
            self.assertEqual(a, b)
            self.assertEqual(reg.sha256_hex(a), reg.sha256_hex(b))

    def test_tarball_contains_bundle_files(self):
        with TemporaryDirectory() as td:
            proj = _make_project(Path(td))
            from lateralus_lang.package_manager import PackageBundle
            manifest = ProjectManifest.from_file(proj / "lateralus.toml")
            bundle = PackageBundle.create(proj, manifest)
            data = reg.build_tarball(proj, bundle.files)
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
                names = tar.getnames()
            self.assertIn("lateralus.toml", names)
            self.assertIn("src/main.ltl", names)


class TestPublishFetchRoundtrip(unittest.TestCase):
    def test_publish_then_add(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            registry_dir = root / "registry"
            proj = _make_project(root / "src")
            result = reg.publish_package(proj, registry_url=str(registry_dir))
            self.assertEqual(result["name"], "demo")
            self.assertEqual(result["version"], "0.1.0")
            self.assertEqual(len(result["sha256"]), 64)

            # Static layout on disk
            index = json.loads((registry_dir / "index.json")
                               .read_text())
            entry = index["packages"]["demo"]["versions"]["0.1.0"]
            self.assertEqual(entry["sha256"], result["sha256"])
            tarball = registry_dir / entry["file"]
            self.assertTrue(tarball.exists())
            self.assertEqual(reg.sha256_hex(tarball.read_bytes()),
                             result["sha256"])

            # Consume from a fresh project
            consumer = _make_project(root / "dst", name="consumer")
            out = reg.add_dependency(consumer, "demo",
                                     registry_url=str(registry_dir))
            self.assertEqual(out["version"], "0.1.0")
            vendored = consumer / "vendor" / "demo" / "src" / "main.ltl"
            self.assertTrue(vendored.exists())

            # Manifest + lockfile pin
            manifest = ProjectManifest.from_file(consumer / "lateralus.toml")
            self.assertIn("demo", manifest.dependencies)
            lock = LockFile.from_file(consumer / LOCK_FILE)
            self.assertEqual(lock.entries["demo"].integrity,
                             f"sha256-{result['sha256']}")

    def test_republish_refused_without_force(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            registry_dir = root / "registry"
            proj = _make_project(root)
            reg.publish_package(proj, registry_url=str(registry_dir))
            with self.assertRaises(reg.RegistryError):
                reg.publish_package(proj, registry_url=str(registry_dir))
            # force works
            reg.publish_package(proj, registry_url=str(registry_dir),
                                force=True)

    def test_resolve_picks_highest_matching(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            registry_dir = root / "registry"
            for v in ("0.1.0", "0.2.0", "1.0.0"):
                proj = _make_project(root / f"p{v}", version=v)
                reg.publish_package(proj, registry_url=str(registry_dir))
            index = reg.fetch_index(str(registry_dir))
            version, _ = index.resolve("demo", "*")
            self.assertEqual(version, "1.0.0")
            version, _ = index.resolve("demo", "^0.1.0")
            self.assertEqual(version, "0.2.0")
            version, _ = index.resolve("demo", "~0.1.0")
            self.assertEqual(version, "0.1.0")
            with self.assertRaises(reg.RegistryError):
                index.resolve("demo", "^9.0.0")
            with self.assertRaises(reg.RegistryError):
                index.resolve("nonexistent", "*")


class TestIntegrity(unittest.TestCase):
    def test_tampered_tarball_rejected(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            registry_dir = root / "registry"
            proj = _make_project(root / "src")
            reg.publish_package(proj, registry_url=str(registry_dir))
            tarball = registry_dir / "packages" / "demo-0.1.0.tar.gz"
            data = bytearray(tarball.read_bytes())
            data[-20] ^= 0xFF
            tarball.write_bytes(bytes(data))
            consumer = _make_project(root / "dst", name="consumer")
            with self.assertRaises(reg.RegistryError):
                reg.fetch_package("demo", project_dir=consumer,
                                  registry_url=str(registry_dir))

    def test_lockfile_pin_mismatch_rejected(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            registry_dir = root / "registry"
            proj = _make_project(root / "src")
            reg.publish_package(proj, registry_url=str(registry_dir))
            consumer = _make_project(root / "dst", name="consumer")
            reg.add_dependency(consumer, "demo",
                               registry_url=str(registry_dir))
            # Attacker re-publishes different bytes under the same
            # version (force) and updates the index to match.
            (proj / "src" / "main.ltl").write_text("// tampered\n")
            reg.publish_package(proj, registry_url=str(registry_dir),
                                force=True)
            lock = LockFile.from_file(consumer / LOCK_FILE)
            with self.assertRaises(reg.RegistryError):
                reg.fetch_package("demo", project_dir=consumer,
                                  registry_url=str(registry_dir),
                                  lock=lock)

    def test_unpack_rejects_traversal(self):
        import gzip
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            payload = b"evil"
            info = tarfile.TarInfo(name="../evil.txt")
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
        data = gzip.compress(buf.getvalue(), mtime=0)
        with TemporaryDirectory() as td:
            with self.assertRaises(reg.RegistryError):
                reg.unpack_tarball(data, Path(td) / "dest")


class TestUrlResolution(unittest.TestCase):
    def test_override_and_env(self):
        import os
        self.assertEqual(reg.resolve_registry_url(override="http://x/"),
                         "http://x")
        old = os.environ.get("LATERALUS_REGISTRY")
        os.environ["LATERALUS_REGISTRY"] = "http://env.example/"
        try:
            self.assertEqual(reg.resolve_registry_url(),
                             "http://env.example")
        finally:
            if old is None:
                del os.environ["LATERALUS_REGISTRY"]
            else:
                os.environ["LATERALUS_REGISTRY"] = old

    def test_manifest_registry_section(self):
        with TemporaryDirectory() as td:
            proj = _make_project(Path(td))
            text = (proj / "lateralus.toml").read_text()
            (proj / "lateralus.toml").write_text(
                text + '\n[registry]\nurl = "http://from-toml.example"\n')
            self.assertEqual(reg.resolve_registry_url(proj),
                             "http://from-toml.example")


if __name__ == "__main__":
    unittest.main()
