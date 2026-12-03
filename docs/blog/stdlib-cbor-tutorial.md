# CBOR in Lateralus: Concise Binary Object Representation (RFC 8949)

## 1. Introduction

JSON won the wire because it's human-readable — but it pays for that in
bytes, parse time, and ambiguity (is `1` a number or a string? is `01`
legal? what about duplicate keys?). **CBOR** — *Concise Binary Object
Representation*, RFC 8949 — keeps JSON's data model and drops the text:
a few bits of header plus raw bytes, self-describing, canonicalizable,
and trivially implementable. It is the encoding underneath COSE
( CBOR Object Signing and Encryption ), IoT telemetry (LwM2M), and a
growing share of RPC and config formats.

Lateralus ships an encoder and decoder in `stdlib/cbor.ltl`. This tutorial
walks the wire format, the module's API, and pinned RFC 8949 vectors.

## 2. The CBOR Wire Format

Every data item starts with a **head byte**: the top 3 bits are the
*major type*, the low 5 bits are the *additional information* (the
argument).

| Major type | Additional info | Meaning |
| :--- | :--- | :--- |
| 0 | uint N | unsigned integer `N` |
| 1 | uint N | negative integer `−1 − N` |
| 2 | byte string | `N` raw bytes follow |
| 3 | text string | `N` UTF-8 bytes follow |
| 4 | array | `N` data items follow |
| 5 | map | `N` key/value pairs follow |
| 6 | tag | `N` is a tag number; the tagged item follows |
| 7 | simple/float | `N` selects false/true/null/float values |

The additional info has its own ladder:

- `0..23` — the value itself, inline in the head byte.
- `24` — one following byte holds the value (24–255).
- `25` — two following bytes, big-endian (256–65535).
- `26` — four following bytes, big-endian (up to 2³²−1).
- `27` — eight following bytes (unsupported by this module).
- `31` — indefinite-length break (unsupported; the module requires
  definite lengths).

So `1000` encodes as `0x19 0x03 0xe8` (major 0, info 25, then the
16-bit payload) and `-1` encodes as `0x20` (major 1, info 0 → `−1−0`).

## 3. The `stdlib/cbor.ltl` API

| Function | Signature | Notes |
| :--- | :--- | :--- |
| `cbor_encode` | `(v) -> list` | Any `int`, `str`, `bool`, `null`, `list`, or `map` → CBOR bytes |
| `cbor_decode` | `(bytes) -> value` | First CBOR item in `bytes`; panics on unsupported input |
| `cbor_mt_uint` … `cbor_mt_simple` | `() -> int` | Major-type constants 0–7 |

Value model: `typeof` distinguishes `"null"`, `"bool"`, `"int"`, `"str"`,
`"list"`, and `"map"`. One asymmetry to know: `cbor_decode` returns plain
Lateralus values, so a decoded byte string and a decoded array are both
`list` — the major type is not preserved at the value level. Tags
(major type 6) are passed through to the tagged item, and floats
(major type 7, info ≥ 25) are not supported.

## 4. Pinned Vectors

`tests/stdlib_cbor_tutorial.ltl` pins encodings straight from RFC 8949's
canonical examples:

| Value | Encoding | Head breakdown |
| :--- | :--- | :--- |
| `0` | `00` | uint, inline 0 |
| `23` | `17` | uint, inline max (23) |
| `24` | `18 18` | uint, 1-byte length follows |
| `1000` | `19 03 e8` | uint, 2-byte length |
| `70000` | `1a 00 01 11 70` | uint, 4-byte length |
| `-1` | `20` | nint, `−1−0` |
| `-24` | `37` | nint, inline 23 |
| `-1000` | `39 03 e7` | nint, 2-byte (`−1−999`) |
| `""` | `60` | empty text string |
| `"a"` | `61 61` | 1-byte text "a" |
| `"dog"` | `63 64 6f 67` | 3-byte text "dog" |
| `[1,2,3]` | `83 01 02 03` | array of 3 |
| `[[1,2],[3]]` | `82 82 01 02 81 03` | nested arrays |
| `{"a":1}` | `a1 61 61 01` | map, 1 pair |
| `{"a":1,"b":[2,3]}` | `a2 61 61 01 61 62 82 02 03` | map with array value |
| `true` / `false` / `null` | `f5` / `f4` / `f6` | simple values |
| `h'01020304'` | `44 01 02 03 04` | byte string (decode side) |

Round-trip tests cover `int`, negative `int`, `str`, and nested
`[int, str, [int]]` structures through `encode → decode`.

## 5. Running the Example

`examples/cbor_tutorial.ltl` walks the format interactively: the
additional-info ladder on integers, negative integers, text strings,
arrays, a nested round-trip, a map encode, and the simple values:

```shell
$ python -m lateralus_lang check examples/cbor_tutorial.ltl
✓ examples/cbor_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_cbor_tutorial.ltl
✓ tests/stdlib_cbor_tutorial.ltl: OK
```

## 6. Going Further

- For canonical output (deterministic bytes for signing/hashing), sort
  map keys and use definite lengths — this module already emits
  definite lengths and shortest-form heads, but map iteration order is
  not specified, so canonical CBOR (CTAP2 / RFC 8949 §4.2) wants an
  explicit key sort before encoding security-sensitive payloads.
- Pair with `stdlib/json.ltl` at trust boundaries: CBOR for the wire,
  JSON for human inspection and debugging.
- If you need floats, half-precision, tags, or indefinite lengths, this
  module will panic — those are deliberate scope cuts; extend
  `_enc_head`/`_dec` rather than working around them.
