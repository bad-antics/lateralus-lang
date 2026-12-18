"""
Lateralus Package Registry MVP (tools/registry)
Provides static index management, publishing, and SHA-256 pinned addition of packages.
"""

import os
import sys
import json
import hashlib
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional

REGISTRY_DIR_NAME = ".lateralus_registry"
DEFAULT_REGISTRY_INDEX = "registry.json"
LOCKFILE_NAME = "lateralus.lock"
MANIFEST_NAME = "lateralus.toml"

class RegistryError(Exception):
    """Raised when registry operations fail."""
    pass

def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

class PackageRegistry:
    def __init__(self, registry_root: Path):
        self.registry_root = Path(registry_root)
        self.index_path = self.registry_root / DEFAULT_REGISTRY_INDEX
        self.packages_dir = self.registry_root / "packages"
        self._ensure_structure()

    def _ensure_structure(self) -> None:
        self.registry_root.mkdir(parents=True, exist_ok=True)
        self.packages_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self.save_index({"packages": {}})

    def load_index(self) -> Dict[str, Any]:
        if not self.index_path.exists():
            return {"packages": {}}
        try:
            with open(self.index_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            raise RegistryError(f"Failed to load registry index: {e}")

    def save_index(self, index_data: Dict[str, Any]) -> None:
        try:
            with open(self.index_path, "w", encoding="utf-8") as f:
                json.dump(index_data, f, indent=2)
        except Exception as e:
            raise RegistryError(f"Failed to save registry index: {e}")

    def publish_package(self, package_name: str, version: str, archive_path: Path) -> Dict[str, Any]:
        """Publish a package archive to the registry with SHA-256 checksumming."""
        if not archive_path.exists():
            raise RegistryError(f"Package archive not found: {archive_path}")

        file_hash = compute_sha256(archive_path)
        
        # Target storage in registry packages directory
        pkg_version_dir = self.packages_dir / package_name / version
        pkg_version_dir.mkdir(parents=True, exist_ok=True)
        
        dest_archive = pkg_version_dir / archive_path.name
        shutil.copy2(archive_path, dest_archive)

        index = self.load_index()
        if package_name not in index["packages"]:
            index["packages"][package_name] = {"versions": {}}

        index["packages"][package_name]["versions"][version] = {
            "filename": archive_path.name,
            "sha256": file_hash,
            "size": archive_path.stat().st_size
        }
        
        self.save_index(index)
        return {
            "package": package_name,
            "version": version,
            "sha256": file_hash,
            "path": str(dest_archive)
        }

    def get_package_info(self, package_name: str, version: Optional[str] = None) -> Dict[str, Any]:
        index = self.load_index()
        packages = index.get("packages", {})
        if package_name not in packages:
            raise RegistryError(f"Package '{package_name}' not found in registry.")

        versions = packages[package_name].get("versions", {})
        if not versions:
            raise RegistryError(f"No versions available for package '{package_name}'.")

        if version is None:
            # Resolve latest semantic version or sort lexicographically
            version = sorted(versions.keys())[-1]

        if version not in versions:
            raise RegistryError(f"Version '{version}' of package '{package_name}' not found.")

        return {
            "package": package_name,
            "version": version,
            "metadata": versions[version],
            "download_path": self.packages_dir / package_name / version / versions[version]["filename"]
        }


def lateralus_publish(registry_root: Path, package_name: str, version: str, archive_path: Path) -> None:
    """CLI handler for `lateralus publish`."""
    registry = PackageRegistry(registry_root)
    res = registry.publish_package(package_name, version, archive_path)
    print(f"Successfully published {res['package']} v{res['version']}")
    print(f"SHA-256: {res['sha256']}")


def lateralus_add(registry_root: Path, project_dir: Path, package_name: str, version: Optional[str] = None) -> None:
    """CLI handler for `lateralus add` with SHA-256 pinning and lockfile generation."""
    registry = PackageRegistry(registry_root)
    pkg_info = registry.get_package_info(package_name, version)
    
    resolved_version = pkg_info["version"]
    sha256_checksum = pkg_info["metadata"]["sha256"]
    
    project_dir = Path(project_dir)
    lockfile_path = project_dir / LOCKFILE_NAME
    
    # Load or initialize lockfile
    lock_data = {"dependencies": {}}
    if lockfile_path.exists():
        try:
            with open(lockfile_path, "r", encoding="utf-8") as f:
                lock_data = json.load(f)
        except Exception:
            pass

    lock_data["dependencies"][package_name] = {
        "version": resolved_version,
        "sha256": sha256_checksum,
        "registry": str(registry_root)
    }

    with open(lockfile_path, "w", encoding="utf-8") as f:
        json.dump(lock_data, f, indent=2)

    print(f"Added {package_name} v{resolved_version} [pinned sha256: {sha256_checksum[:12]}...] to {LOCKFILE_NAME}")