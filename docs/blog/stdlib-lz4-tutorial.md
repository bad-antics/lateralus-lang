# LZ4 Block Compression in Lateralus: stdlib/lz4.ltl

## 1. Introduction

`stdlib/lz4.ltl` implements the **LZ4 block format** in pure
Lateralus: a byte-list compressor/decompressor pair with a 4KB hash
table, 64KB max offset, and the standard token/literal/match layout.
No frame format — just raw blocks.

## 2. The `stdlib/lz4.ltl` API

| Function | Purpose |
|---|---|
| `compress(src: list)` | Byte list → LZ4 block byte list |
| `decompress(src: list)` | LZ4 block byte list → original bytes |

Constants: `LZ4_MINMATCH=4`, `LZ4_HASH_BITS=12`, `LZ4_MF_LIMIT=12`,
`LZ4_LAST_LITS=5`, `LZ4_MAXD=65535`.

## 3. Wire Format (pinned)

- **Token byte**: high nibble = literal length (15 → extended via
  `emit_var_len` adding bytes until one <255), low nibble =
  `match_length - 4` (also extended).
- **Literals** follow the token, then a **2-byte little-endian match
  offset**, then match-length extension if needed.
- **Small inputs** (`len < 17`): single literal run — token
  `lit_len<<4` (or `0xF0` + varint for len ≥15), raw bytes, done.
  `compress(bytes_of("0123456789"))` → `[0xA0, '0'..'9']`.
- `decompress` reads token → literals → offset → match copy; returns
  early when input is exhausted after literals.

## 4. Pinned Edge-Case Vectors

- 10-byte input → `[0xA0] + literals` (11 bytes total).
- 15-byte input → `[0xF0, 0x00] + literals` (17 bytes).
- Hand-built `[0x30, 97, 98, 99]` decompresses to `[97,98,99]`
  (token `0x30` = 3 literals, 0-length match nibble ignored at EOF).
- `decompress(compress(x)) == x` for empty, small, and repetitive
  inputs (verified for a 72-byte repeated string exercising matches).

## 5. Runnable Example

`examples/examples/lz4_tutorial.ltl`-style demo compresses a small literal
block and a repetitive buffer, prints sizes and token bytes, and
verifies both roundtrips — run with
`lateralus run examples/lz4_tutorial.ltl`.

## 6. Exercises

1. Add `compress_safe` with explicit block-size chunking.
2. Implement `ratio(src)` reporting compressed/original percent.
3. Write a `lz4_frame` wrapper adding magic `0x184D2204` headers.
4. Benchmark `hash4` collision behavior on adversarial inputs.
