# Hex / Base64 / URL Encoding in Lateralus: stdlib/encoding.ltl

## 1. Introduction

`stdlib/encoding.ltl` bundles three byte/text codecs: lowercase hex,
standard-alphabet base64 (RFC 4648), and percent-encoding for URLs.
All operate on byte lists (`hex_*`, `base64_*`) or strings (`url_*`).

## 2. The `stdlib/encoding.ltl` API

| Function | Direction |
|---|---|
| `hex_encode(bytes)` / `hex_decode(s)` | bytes ↔ lowercase hex |
| `base64_encode(bytes)` / `base64_decode(s)` | bytes ↔ base64 |
| `url_encode(s)` / `url_decode(s)` | string ↔ percent-encoded |

## 3. Pinned Edge-Case Vectors

- **Hex**: `hex_encode([0,255,128,15,16])` → `"00ff800f10"`
  (lowercase, zero-padded nibbles).
- **`hex_decode` quirks**: processes pairs while `i+1 < len` —
  `"abc"` → `[171]` (trailing `c` dropped); invalid digits map to `0`
  via `_hex_digit` — `"zz"` → `[0]`. Uppercase hex accepted.
- **Base64**: standard `+/` alphabet with `=` padding —
  RFC 4648 vectors: `[104]`→`"aA=="`, `[104,101]`→`"aGU="`,
  `[104,101,108]`→`"aGVs"`, `"aGVsbG8="`→`Hello` bytes.
- **`base64_decode` quirk**: loop requires `i+3 < len(s)` — a trailing
  unpadded fragment of 2–3 chars is **silently dropped**
  (`"aGVsbG8"` → only the first complete group decodes).
- **Padding**: `s[i+2] == "="` skips the second output byte,
  `s[i+3] == "="` skips the third.
- **`url_encode`**: safe set is RFC 3986 unreserved
  (`A-Z a-z 0-9 - _ . ~`); everything else → `%HH` uppercase hex.
  `"a/b?c=d&e"` → `"a%2Fb%3Fc%3Dd%26e"`.
- **`url_decode` quirks**: `'+'` decodes to space (form-style, not
  pure RFC 3986); `'%'` followed by fewer than 2 chars stays literal
  (`"100%"` → `"100%"`, `"a%4"` → `"a%4"`); invalid hex digits → 0.

## 4. Runnable Example

`examples/encoding_tutorial.ltl` hex/base64/url-encodes `Hello`,
prints each encoding, and decodes back — run with
`lateralus run examples/encoding_tutorial.ltl`.

## 5. Exercises

1. Add `base64url_encode/decode` (`-`/`_` alphabet, no padding).
2. Write strict variants rejecting invalid digits instead of →0.
3. Implement `url_decode` without `+`→space (RFC 3986 pure).
4. Add `quoted_printable_encode` for email headers.
