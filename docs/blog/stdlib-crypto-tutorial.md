# `stdlib/crypto.ltl`: Hashing, HMAC, and Password Storage in Lateralus

## 1. Introduction

Most programs that touch secrets need the same handful of primitives:
a hash function, a keyed MAC, a slow key-derivation function for
passwords, a timing-safe comparison, and some encoding glue. Lateralus
collects all of it behind one small, dependency-free surface in
`stdlib/crypto.ltl` (v1.4.0) — a thin, readable wrapper around the
cryptographic built-ins the compiler's Python backend ships in every
generated program.

This tutorial walks through that API, pins exact test vectors for
every function, and is honest about a real limitation in the current
toolchain that any contributor writing a stdlib tutorial will hit.

---

## 2. The `stdlib/crypto.ltl` API

| Function | Delegates to | Description |
| :--- | :--- | :--- |
| `hash_sha256(data)` | `sha256` | SHA-256 hex digest |
| `hash_sha512(data)` | `sha512` | SHA-512 hex digest |
| `hash_blake2b(data)` | `blake2b` | BLAKE2b hex digest (32-byte default) |
| `hash_sha3(data)` | `sha3_256` | SHA3-256 hex digest |
| `hash_md5(data)` | `md5` | MD5 hex digest (checksums only — not for security) |
| `hmac(key, message)` | `hmac_sha256` | HMAC-SHA256 hex digest |
| `derive_key(password, salt, iterations)` | `pbkdf2` | PBKDF2-HMAC-SHA256 |
| `encrypt` / `decrypt` | `fernet_encrypt` / `fernet_decrypt` | Fernet symmetric encryption (requires the optional `cryptography` package) |
| `secure_bytes(n)` | `random_bytes` | `n` cryptographically secure random bytes |
| `secure_hex(n)` | `random_hex` | `n` random bytes as a hex string |
| `secure_token(n)` | `random_urlsafe` | `n`-byte URL-safe random token |
| `to_base64` / `from_base64` | `b64_encode` / `b64_decode` | Base64 codec |
| `to_hex` / `from_hex` | `hex_encode` / `hex_decode` | Hex codec |
| `safe_compare(a, b)` | `constant_time_compare` | Timing-safe equality check |
| `hash_password(password, salt)` | `derive_key(..., 100000)` | PBKDF2 with the OWASP-minimum 100,000 iterations |
| `verify_password(password, salt, expected_hash)` | `hash_password` + `safe_compare` | Re-derive and compare in constant time |

Every one of these delegates to a function the Python codegen backend
injects into the preamble of *every* compiled `.ltl` program —
`sha256`, `hmac_sha256`, `pbkdf2`, `b64_encode`, `constant_time_compare`,
and so on all wrap Python's `hashlib`, `hmac`, and `base64` directly.
That matters for the next section.

---

## 3. A runtime limitation worth knowing

`stdlib/crypto.ltl` type-checks cleanly (`lateralus check stdlib/crypto.ltl`
succeeds), and its logic is correct and runnable — but at the time of
writing, `import <name>` in the current toolchain does **not** load an
arbitrary `.ltl` file from `stdlib/` by that name. `import crypto` only
resolves to a small fixed alias table in the Python codegen backend
(`lateralus_lang/codegen/python.py`) that binds the name to the
`lateralus_lang.crypto_engine` Python module; it does not read
`stdlib/crypto.ltl`'s source at all. A module without an entry in that
table (e.g. `import totp`) fails at run time with
`ModuleNotFoundError`, even though `lateralus check` passed.

The practical consequence: a tutorial example cannot write
`import stdlib.crypto` and then call `hash_sha256(...)` and expect
Lateralus to load the module from disk. `examples/crypto_tutorial.ltl`
and `tests/stdlib_crypto_tutorial.ltl` work around this the only way
that is actually honest about today's toolchain: they define the same
public functions `stdlib/crypto.ltl` declares, with identical bodies,
and call the underlying preamble built-ins (`sha256`, `hmac_sha256`,
`pbkdf2`, `b64_encode`, `constant_time_compare`, ...) directly. This
exercises the exact delegation `stdlib/crypto.ltl` performs and proves
it is correct — it just does not exercise Lateralus's (currently
nonfunctional) `.ltl`-module-loading path. If that import path gets
wired up, these two files become a one-line `import` away from calling
`stdlib/crypto.ltl` itself instead of a copy of it.

Similarly, the `lateralus test` subcommand (intended to run
`pub fn test_*() -> bool` functions in a `.ltl` file, see
`tests/stdlib_spiral_wave_*.ltl` for the convention) currently crashes
with `AttributeError: 'CompileResult' object has no attribute 'code'`
on every `.ltl` file, including the ones in this tutorial. That bug is
in `lateralus_lang/__main__.py`'s `test` command and is out of scope
for this doc-only tutorial; `tests/stdlib_crypto_tutorial.ltl` is
written in the project's established `test_*` convention for when it's
fixed, but today it is verified through `lateralus check` and through
the pytest suite below, not through `lateralus test`.

---

## 4. Pinned test vectors

All vectors below come straight from Python's `hashlib` / `hmac` /
`base64` — the exact libraries the preamble built-ins wrap — and are
asserted both inside `examples/crypto_tutorial.ltl` (via `assert_eq`)
and in `tests/test_stdlib_crypto_tutorial.py` (by running the compiled
example and by calling `hashlib`/`hmac`/`base64` directly).

| Function | Input | Output |
| :--- | :--- | :--- |
| `hash_sha256` | `"abc"` | `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` |
| `hash_sha512` | `"abc"` | `ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f` |
| `hash_blake2b` | `"abc"` | `bddd813c634239723171ef3fee98579b94964e3bb1cb3e427262c8c068d52319` |
| `hash_sha3` | `"abc"` | `3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532` |
| `hash_md5` | `"abc"` | `900150983cd24fb0d6963f7d28e17f72` |
| `hmac("key", msg)` | `msg = "The quick brown fox jumps over the lazy dog"` | `f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8` |
| `hash_password(pwd, salt)` | `pwd = "correct-horse-battery-staple"`, `salt = "somesalt"` | `f4dd6b2e6567d2765193363315124341b9decfee6000f5ceb610f0dede1fb1e6` |
| `to_base64` | `"hello world"` | `aGVsbG8gd29ybGQ=` |
| `to_hex` | `"abc"` | `616263` |

`verify_password` and `safe_compare` are boolean, so they're pinned by
behavior instead: `verify_password` must accept the correct
password/salt pair and reject a wrong password against the same hash;
`safe_compare` must return `true` for equal strings and `false`
otherwise.

---

## 5. Running the example

```shell
$ lateralus check examples/crypto_tutorial.ltl
✓ examples/crypto_tutorial.ltl: OK
$ lateralus check tests/stdlib_crypto_tutorial.ltl
✓ tests/stdlib_crypto_tutorial.ltl: OK
$ lateralus run examples/crypto_tutorial.ltl
=== Lateralus stdlib/crypto.ltl Tutorial ===
sha256('abc')    = ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
...
All stdlib/crypto.ltl vectors verified.
```

The example uses `assert_eq`/`assert_true` on every pinned vector, so
a regression in any of the underlying `hashlib`/`hmac`/`base64` shims
makes `lateralus run` exit non-zero instead of silently printing a
wrong value. `tests/test_stdlib_crypto_tutorial.py` runs the same
compiled example under pytest and additionally checks the vectors
against Python's `hashlib`/`hmac`/`base64` directly.

---

## 6. Going further

- `hash_md5` exists for checksums only — never use it for anything
  security-sensitive (collision resistance is broken).
- `hash_password`'s 100,000 PBKDF2 iterations is the OWASP *minimum*
  for PBKDF2-HMAC-SHA256 as of this writing; raise it if your threat
  model allows the added latency, or prefer `stdlib/argon2.ltl` for
  new designs — Argon2id resists GPU/ASIC cracking far better than
  PBKDF2.
- `encrypt`/`decrypt` (Fernet) require the optional `cryptography`
  PyPI package; without it they raise `RuntimeError` with an
  install hint rather than failing silently.
- Always reach for `safe_compare` instead of `==` when comparing
  secrets (MACs, password hashes, tokens) — a naive string comparison
  short-circuits on the first mismatched byte and leaks timing
  information an attacker can use to recover a secret one byte at a
  time.
