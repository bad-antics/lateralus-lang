# Lateralus package registry (static, no server)

The registry is a static directory. Host it on Cloudflare Pages, an
S3/R2 bucket with static website hosting, GitHub Pages, or any plain
file server. There is no registry process to run and no database:
`index.json` plus tarballs are the whole thing.

```
<registry root>/
    index.json
    packages/<name>/<name>-<version>.tar.gz
    packages/<name>/<name>-<version>.tar.gz.sha256
```

`index.json` (format 1) maps each package and version to its tarball
path, byte size, manifest summary, and the **SHA-256 pin** of the
tarball. Tarballs are packed reproducibly (sorted entries, zeroed
mtime/uid/gid, normalised modes, gzip mtime 0), so the same source
tree always produces the same pin.

## Publish

In your project (which needs a `lateralus.toml` with `[package] name`
and `version`):

```toml
# lateralus.toml
[package]
name = "math-ext"
version = "1.2.0"
# include = ["src/**/*.ltl", "README.md"]   # optional; defaults shown in registry.py

[registry]
url = "file:///srv/lateralus-registry"      # or https://…, s3://…
```

```bash
lateralus publish --dry-run        # pack in memory, print files/size/SHA-256, upload nothing
lateralus publish                  # upload tarball + sidecar, then update index.json
lateralus publish --registry ./my-registry --out math-ext-1.2.0.tar.gz
```

Rules enforced by `publish`:

- Package names match `^[a-z][a-z0-9_-]*$`; versions are semver.
- **Published versions are immutable.** Re-publishing the same
  name+version with different bytes is refused; identical bytes are
  a no-op. Bump the version instead — existing SHA-256 pins must keep
  resolving to the same bytes forever.
- The tarball is uploaded before `index.json`, so readers never see
  an index entry pointing at a missing tarball.

### Getting the directory onto a static host

`publish` writes directly to `file://`/plain-path registries and to
`s3://bucket/prefix` (when `boto3` is installed; set
`LATERALUS_REGISTRY_S3_ENDPOINT` for R2). For a plain static bucket,
publish locally and sync — the directory *is* the registry:

```bash
lateralus publish --registry ./registry-out
aws s3 sync ./registry-out s3://my-bucket/            # S3
rclone sync ./registry-out r2:my-bucket/              # R2
wrangler pages deploy ./registry-out                  # Cloudflare Pages
```

`https://` publish PUTs the three files and sends
`Authorization: Bearer $LATERALUS_REGISTRY_TOKEN` when that variable
is set; use it only behind an endpoint that accepts PUT (pre-signed
URL gateway / WebDAV). A bare static host will reject the PUT and
`publish` says so instead of pretending.

Cache headers: serve `index.json` with a short TTL (it changes on
every publish) and tarballs as immutable (they never change). See
`_headers` in this directory for the Cloudflare Pages version; the
S3/R2 equivalent is `Cache-Control` metadata on sync.

## Add (consume)

```bash
lateralus add math-ext                 # highest version -> vendor/math-ext/
lateralus add math-ext@^1.0            # highest 1.x
lateralus add math-ext --version 1.2.0
lateralus add math-ext --registry file:///srv/lateralus-registry
lateralus add math-ext --sha256 <expected-pin>
```

`add`:

1. Fetches `index.json`, resolves the version spec (`*`, exact,
   `^`, `~`, `>=`/`<` ranges — same `SemVer.compatible_with` rules
   as the rest of the package manager; prereleases only when the
   spec names one).
2. Downloads the tarball and **verifies its SHA-256 against the
   index pin (and `--sha256` if given) before unpacking anything**.
3. Unpacks into `vendor/<name>/`, rejecting absolute paths, `..`
   traversal, symlinks/hardlinks and non-file entries. The unpack is
   staged beside the destination and swapped in atomically.
4. Pins the verified digest in `lateralus-lock.json`
   (`integrity: sha256-…`) and in
   `vendor/<name>/.lateralus-package.json`, and records the
   dependency in `lateralus.toml`. A later `add` that would change
   a locked digest is refused unless `--force` is passed.

`lateralus add <name> --path …` / `--git …` keep their previous
manifest-only behaviour and do not touch the registry or `vendor/`.

## Rebuilding the index

If `index.json` is lost or a tarball was uploaded by hand, rebuild
the index from the tarballs on disk (name/version/description are
read back out of each tarball's `lateralus.toml`; digests are
recomputed from the bytes):

```bash
python3 tools/registry/build_index.py ./registry-out
python3 tools/registry/build_index.py ./registry-out --check   # verify only
```

## Files in this directory

- `README.md` — this file.
- `index.json` — an empty format-1 index to seed a new registry.
- `_headers` — Cloudflare Pages cache headers.
- `build_index.py` — rebuild/verify `index.json` from tarballs.

Implementation: `lateralus_lang/registry.py`; CLI wiring in
`lateralus_lang/__main__.py` (`lateralus publish` / `lateralus add`)
and `lateralus_lang/package_manager.py` (`ltlpkg publish` / `add`).
Tests: `tests/test_registry.py` (local `file://` registry, no
network).
