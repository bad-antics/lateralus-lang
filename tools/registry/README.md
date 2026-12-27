# Lateralus Package Registry (static)

A Lateralus package registry is a **static directory** — no server code,
no database. Host it on S3, Cloudflare R2, Cloudflare Pages, GitHub
Pages, or any plain file host. The client (`lateralus publish` /
`lateralus add`, implemented in `lateralus_lang/registry.py`) does all
the work.

## Layout

```
<registry>/
  index.json                          ← every package + release + SHA-256
  packages/
    <name>-<version>.tar.gz           ← one reproducible tarball per release
```

`index.json`:

```json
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
```

This directory is a ready-to-deploy empty registry: `index.json` starts
with zero packages and `packages/` is empty.

## Publishing

From a project directory (one containing `lateralus.toml`):

```bash
# Point the CLI at this registry — first match wins:
#   1. --registry flag   2. $LATERALUS_REGISTRY
#   3. [registry] url in lateralus.toml   4. https://registry.lateralus.dev
lateralus publish --registry /path/to/this/dir        # local staging
lateralus publish --registry https://registry.example.com

# Preview only:
lateralus publish --dry-run
```

What publish does:

1. Packs the project (the `PackageBundle` file set: `src/**`,
   `tests/**`, `docs/**`, `examples/**`, `lateralus.toml`, `README.md`,
   `LICENSE*`) into a **reproducible** `.tar.gz` — sorted entries, zeroed
   mtimes and owners, gzip mtime 0. The same source tree always produces
   the same bytes.
2. Computes the tarball's **SHA-256**.
3. Uploads the tarball to `packages/<name>-<version>.tar.gz`.
4. Adds the release (file, sha256, size) to `index.json`.

**Releases are immutable.** Publishing a version that already exists is
refused; bump the version instead. `--force` overrides, and doing so
invalidates every lockfile pin of that release — which is the point:
pins are how consumers detect it.

## Consuming

```bash
lateralus add demo                 # latest version
lateralus add demo --version "^0.1.0"
```

`add` resolves the spec against `index.json`, downloads the tarball,
and then verifies **twice** before unpacking into `vendor/<name>/`:

1. SHA-256 of the downloaded bytes must equal `index.json`.
2. If `lateralus-lock.json` already pins that name@version, the digest
   must equal the pin.

The resolved release is pinned in `lateralus-lock.json`
(`integrity: "sha256-<hex>"`), so every later install is checked
against the exact bytes that were first published.

## Deploying

Build the tree locally (publish into a local directory), then sync:

**S3**
```bash
aws s3 sync ./registry s3://my-lateralus-registry \
  --exclude "packages/*" --include "index.json" --cache-control "no-cache"
aws s3 sync ./registry/packages s3://my-lateralus-registry/packages \
  --cache-control "public, max-age=31536000, immutable"
```
(index.json must never be cached — clients resolve versions through it;
tarballs are immutable, so cache them forever.)

**Cloudflare R2** — same commands with the S3-compatible endpoint:
```bash
aws s3 sync ./registry s3://my-bucket --endpoint-url https://<account>.r2.cloudflarestorage.com
```

**Cloudflare Pages / GitHub Pages / any static host** — deploy this
directory as-is; every file in it is servable statically.

**HTTP uploads** — for registries that accept it, `publish` can PUT
directly to an `https://` base URL; set `LATERALUS_REGISTRY_TOKEN` to
send an `Authorization: Bearer <token>` header on writes. Most static
hosts are deploy-based, so the local-tree + sync flow above is the
recommended path.

## Local development

```bash
python3 tools/registry/serve_local.py 8799   # serves this directory
LATERALUS_REGISTRY=http://127.0.0.1:8799 lateralus add demo
```

## Security notes

- SHA-256 pinning detects swapped or corrupted tarballs, including a
  compromised index *after* first pin (lockfile wins).
- Unpacking refuses absolute paths, `..` escapes, and links.
- The index itself is only as trustworthy as its host; serve it over
  HTTPS and keep write access to the bucket/deploy key tight.
