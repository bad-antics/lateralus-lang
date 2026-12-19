# Lateralus Package Registry Specification & Scaffold

> **Static Registry Protocol (v1.0)**  
> Serverless, deterministic, content-addressable package distribution for the Lateralus ecosystem.

---

## 1. Overview

The Lateralus Package Registry is designed to be **entirely static and serverless**. It can be hosted on any object store or static website host:
- AWS S3 / Cloudflare R2
- Cloudflare Pages / Vercel / Netlify
- GitHub Pages
- MinIO or any standard HTTP web server (nginx, caddy)
- Local directory / filesystem (`file://`)

No custom backend server or dynamic database is required for reading or installing packages.

---

## 2. Directory & URL Layout

```
registry-root/
├── index.json                                   # Catalog index of all available packages & versions
└── packages/
    └── <package-name>/
        └── <version>/
            └── <package-name>-<version>.tar.gz   # Reproducible gzipped tarball
```

### URL Resolution:
- **Catalog Index:** `${REGISTRY_URL}/index.json`
- **Package Archive:** `${REGISTRY_URL}/packages/${NAME}/${VERSION}/${NAME}-${VERSION}.tar.gz`

---

## 3. `index.json` Schema

```json
{
  "schema_version": 1,
  "name": "lateralus-package-registry",
  "updated_at": "2026-11-23T00:00:00Z",
  "packages": {
    "my_lib": {
      "name": "my_lib",
      "description": "Standard utility library for Lateralus",
      "latest": "1.0.0",
      "versions": {
        "1.0.0": {
          "version": "1.0.0",
          "tarball": "packages/my_lib/1.0.0/my_lib-1.0.0.tar.gz",
          "sha256": "sha256-e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
          "size": 4096,
          "main": "src/lib.ltl",
          "dependencies": {},
          "published_at": "2026-11-23T00:00:00Z"
        }
      }
    }
  }
}
```

---

## 4. Reproducible SHA-256 Pinning

Every `.tar.gz` package archive is built deterministically:
1. File ordering is strictly lexicographical.
2. File permissions and timestamps are normalized (`mtime=0`, `uid=0`, `gid=0`).
3. SHA-256 is computed over the resulting archive and recorded in `index.json`.
4. When a package is added via `lateralus add <pkg>`, the client verifies the SHA-256 before extraction.
5. The pinned hash is committed to `lateralus-lock.json`. Any bit drift or unauthorized tampering is rejected with an integrity error.

---

## 5. CLI Workflow

### Publishing a Package
```bash
# Preview the package contents and checksum
lateralus publish --dry-run

# Publish to the default registry (or configured registry URL)
lateralus publish

# Publish to a specific static registry (local path or URL)
lateralus publish --registry ./tools/registry
```

### Adding a Dependency
```bash
# Add latest version from registry into workspace vendor/
lateralus add my_lib

# Add specific semver
lateralus add my_lib --version ^1.0.0

# Add from a custom registry URL
lateralus add my_lib --registry https://registry.lateralus.dev
```

### Installing Dependencies
```bash
# Download and verify all dependencies into vendor/
lateralus install
```

---

## 6. Registry Management CLI

Use `registry_manager.py` for administrative tasks:

```bash
# Initialize a new static registry directory
python registry_manager.py init /path/to/registry

# Re-index an existing directory of tarballs
python registry_manager.py reindex /path/to/registry

# Run a local HTTP mock server for development and testing
python registry_manager.py serve --port 8080 --dir /path/to/registry
```
