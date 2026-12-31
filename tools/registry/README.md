# Static package registry

A Lateralus package registry is just files — no database, no daemon
required to *read* it. A registry directory looks like this:

```
registry/
  index.json                                   # one JSON index
  packages/hello/hello-0.1.0.tar.gz            # one tarball per release
```

`index.json` lists every package, its versions, and each tarball's
`sha256:` digest. Clients verify the digest before installing, so a
tampered tarball is refused even if the index is trusted.

## Reading a registry

Point the client at it with a flag, an environment variable, or the
`[registry]` table in `lateralus.toml` (in that priority order):

```toml
[registry]
url = "https://example.com/registry"   # or: path = "/srv/lateralus-registry"
```

```sh
# Add the latest hello (writes vendor/hello-0.1.0/ + lateralus-lock.json)
lateralus add hello --registry-url https://example.com/registry
lateralus add hello@^0.1.0 --registry-path /srv/lateralus-registry
LATERALUS_REGISTRY_PATH=/srv/lateralus-registry lateralus add hello
```

Version specs: `*` (latest), `=0.1.0` / bare `0.1.0`, `^0.1.0`,
`~0.1.0`, `>=0.1.0`, `>`, `<`, `<=`, `!=`.

## Publishing

```sh
# Into a local directory (then sync it to S3/R2/Pages with your usual tool)
lateralus publish --registry-path /srv/lateralus-registry
lateralus publish --registry-path /srv/lateralus-registry --dry-run   # preview
lateralus publish --registry-path /srv/lateralus-registry --json      # machine-readable

# Over HTTP (the server must accept PUT; see serve.py below)
lateralus publish --registry-url http://localhost:8765
```

Publishing is deterministic: the tarball is built with sorted
entries, fixed mtime/uid/gid, so the same files always produce the
same bytes and the same digest. Re-publishing the same version with
identical content is a no-op ("already published"); re-publishing it
with different content is refused — bump the version instead.

A tarball contains `lateralus.toml`, `src/**/*.ltl`, root-level
`*.ltl`, `tests/**/*.ltl`, `docs/**/*`, `examples/**/*.ltl`,
`README.md`, and `LICENSE*`. (Root-level `.ltl` files used to be
dropped from bundles — that is fixed in this PR.)

## Hosting

| Host | How |
| --- | --- |
| Any static host (S3, R2, GitHub Pages, nginx) | Publish locally, then sync the directory (`aws s3 sync`, `rclone`, `git push`). No server code needed. |
| `serve.py` in this directory | Serves the registry *and* accepts PUT, so `lateralus publish --registry-url http://localhost:8765` works directly. |
| Your own server | Accept `PUT /index.json` and `PUT /packages/<name>/<name>-<version>.tar.gz`. Send `Authorization: Bearer <token>` by setting `LATERALUS_REGISTRY_TOKEN` on the client; `serve.py` checks it when set. |

```sh
python3 tools/registry/serve.py --dir tools/registry/registry --port 8765
```

## Rebuilding the index

If tarballs were copied in by hand or the index was lost:

```sh
python3 tools/registry/build_index.py --dir tools/registry/registry
```

## Demo registry

`tools/registry/registry/` is a working registry with the example
`hello` package (source in `tools/registry/example/hello/`):

```sh
# Serve it locally and fetch from it
python3 tools/registry/serve.py --dir tools/registry/registry --port 8765 &
lateralus add hello --registry-url http://127.0.0.1:8765
```
