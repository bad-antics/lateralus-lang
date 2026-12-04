# RFC 5869 HKDF: HMAC-Based Key Derivation in Lateralus

## 1. Introduction

Raw shared secrets are rarely fit for direct use as encryption keys. A 32-byte
X25519 output is *almost* a key, but "almost" is not a construction: you still
need domain separation between the keys a session derives (encryption key,
MAC key, nonce, transcript hash), a way to stretch a low-entropy secret into
key material, and a standard everyone implements identically.

**HKDF** — *HMAC-based Extract-and-Expand Key Derivation Function*, defined in
[RFC 5869](https://www.rfc-editor.org/rfc/rfc5869) — is that construction. It is
two HMAC calls away from a shared secret and is the KDF underneath TLS 1.3,
WireGuard, the Noise protocol framework, Signal, and age.

Lateralus ships HKDF in `stdlib/hkdf.ltl`, delegating the underlying HMAC to
`stdlib/crypto.ltl`'s `crypto_hmac` (SHA-256, 32-byte output).

## 2. How HKDF Works

HKDF is deliberately simple — two stages:

### Extract

```
PRK = HMAC-Hash(salt, IKM)
```

- `IKM` — input keying material: the shared secret or password.
- `salt` — a non-secret random value; if absent, `HashLen` zero bytes are
  used (RFC 5869 §2.2).
- `PRK` — a *pseudorandom key* of `HashLen` bytes. Extract "cleans" the IKM:
  even a low-entropy or partially biased secret yields a uniform PRK.

### Expand

```
T(0) = empty
T(i) = HMAC-Hash(PRK, T(i-1) || info || i)     for i = 1..N
OKM  = (T(1) || T(2) || ... || T(N))[0..L-1]
```

- `info` — a non-secret context string (e.g. `"enc-key"`, `"mac-key"`). It
  binds each output to its purpose, so two keys derived from the same PRK are
  cryptographically independent.
- `L` — output length in bytes. RFC 5869 caps `L` at `255 * HashLen`
  (8160 bytes for SHA-256).

`derive_key(salt, ikm, info, length)` runs both stages in one call;
`derive_many(prk, base_info, key_len, n)` expands one PRK into `n` distinct
keys by appending the key index to `info`.

## 3. The `stdlib/hkdf.ltl` API

| Function | Signature | Purpose |
| :--- | :--- | :--- |
| `hkdf_extract` | `(salt, ikm) -> list` | PRK = HMAC(salt, IKM); `[]` salt → 32 zero bytes |
| `hkdf_expand` | `(prk, info, length) -> list` | Expand PRK to `length` bytes; `[]` if length > 8160 |
| `hkdf_derive_key` | `(salt, ikm, info, length) -> list` | One-shot extract + expand |
| `hkdf_derive_many` | `(prk, base_info, key_len, n) -> list` | N keys, info suffixed with index |

All byte strings are `list[int]` (0–255). Convert text with
`bytes_of("...")` and inspect with `hex_of(...)` / manual hex loops.

## 4. Pinned Test Vectors

`tests/stdlib_hkdf_tutorial.ltl` pins every stage against
[RFC 5869 Appendix A](https://www.rfc-editor.org/rfc/rfc5869#appendix-A)
(HKDF-SHA-256, Test Cases 1–3), computed independently with HMAC-SHA256.

### Test Case 1 — 22-byte IKM, L = 42

| Stage | Value |
| :--- | :--- |
| IKM | `0x0b` × 22 |
| salt | `0x00 0x01 … 0x0c` |
| info | `0xf0 0xf1 … 0xf9` |
| PRK | `077709362c2e32df0ddc3f0dc47bba6390b6c73bb50f9c3122ec844ad7c2b3e5` |
| OKM | `3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865` |

### Test Case 2 — 80-octet IKM/salt/info, L = 82

| Stage | Value |
| :--- | :--- |
| IKM | `0x00 … 0x4f` (80 octets) |
| salt | `0x60 … 0xaf` (80 octets) |
| info | `0xb0 … 0xff` (80 octets) |
| OKM | `b11e398dc80327a1c8e7f78c596a49344f012eda2d4efad8a050cc4c19afa97c59045a99cac7827271cb41c65e590e09da3275600c2f09b8367793a9aca3db71cc30c58179ec3e87c14c01d5c1f3434f1d87` |

### Test Case 3 — empty salt and info

`hkdf_extract([], ikm)` must behave as if salt were 32 zero bytes
(RFC 5869 §2.2). With IKM = `0x0b` × 22, L = 42:

| Stage | Value |
| :--- | :--- |
| PRK | `19ef24a32c717b167f33a91d6f648bdf96596776afdb6377ac434c1c293ccb04` |
| OKM | `8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8` |

## 5. Running the Example

`examples/hkdf_tutorial.ltl` walks the full lifecycle: extract a PRK,
expand it to 42 bytes, confirm `derive_key` matches the manual two-step,
split the PRK into three per-purpose keys with `derive_many`, exercise the
empty-salt default, and probe the 8160-byte output cap:

```shell
$ python -m lateralus_lang check examples/hkdf_tutorial.ltl
✓ examples/hkdf_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_hkdf_tutorial.ltl
✓ tests/stdlib_hkdf_tutorial.ltl: OK
```

## 6. Going Further

- Derive keys with purpose-bound `info` strings (`"paraloom-session-enc"`,
  `"paraloom-session-mac"`) rather than slicing one long OKM — `info`
  separation is what makes `derive_many` safe.
- For password-based secrets prefer `stdlib/crypto.ltl`'s
  `derive_key(password, salt, iterations)` (PBKDF2-style stretching) and
  reserve HKDF for already-high-entropy inputs like X25519 outputs.
- HKDF is the extract/expand pair inside `stdlib/x25519.ltl`-style key
  agreement flows — `examples/spiral_handshake.ltl` shows a Noise-like
  handshake built on exactly this pattern.
