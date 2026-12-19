# Run-Length Encoding in Lateralus: stdlib/run_length.ltl

## 1. Introduction

Run-length encoding (RLE) compresses consecutive repeated values as
`(value, count)` pairs — trivial to implement, decode, and inspect,
and effective on low-entropy data (images, sparse arrays, telemetry
gaps). `stdlib/run_length.ltl` provides both a paired and a flat
packed representation plus a size-ratio helper.

## 2. Two Formats

- **Pairs**: `[[value, count], ...]` — self-describing, easy to debug.
- **Packed**: `[value, count, value, count, ...]` — flat list, half
  the bracket overhead.

Both encode identically; only the container shape differs.

## 3. The `stdlib/run_length.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `encode_pairs` | `(xs) -> list` | `[[v,c],...]` | `[]`→`[]` |
| `decode_pairs` | `(rle) -> list` | original | expands counts |
| `encode_packed` | `(xs) -> list` | `[v,c,...]` | flat form |
| `decode_packed` | `(packed) -> list` | original | **odd tail dropped** |
| `ratio_permille` | `(orig_len, pair_count) -> int` | permille | `0`→`1000` |

## 4. Pinned Edge-Case Vectors

- `encode_pairs([1,1,2,3,3,3])` → `[[1,2],[2,1],[3,3]]`;
  `[5]` → `[[5,1]]`; `[]` → `[]`.
- Round-trips are exact for both formats, including mixed types
  (`["a","a",7]` → `[["a",2],[7,1]]`).
- **`decode_packed` drops a trailing unpaired element**: the loop
  condition is `i + 1 < len(packed)`, so `[1,2,9]` decodes to `[1,1]`
  and `[7]` decodes to `[]`. Malformed tails are silently ignored —
  always encode with `encode_packed`.
- `ratio_permille(orig_len, pair_count)` =
  `pair_count * 2 * 1000 / orig_len` — packed-list slots per original
  element, in parts per thousand. `ratio_permille(0, n)` returns
  `1000` (defined, not a div-by-zero).

## 5. Runnable Example

`examples/run_length_tutorial.ltl` encodes a mixed run list in both
formats, round-trips it, and prints the permille ratio — run it with
`lateralus run examples/run_length_tutorial.ltl`.

## 6. Exercises

1. Implement `rle_encode_line(xs, max_run)` splitting runs longer than
   `max_run` into chunks (some formats cap count width).
2. Write a PackBits-compatible variant: counts 0–127 literal, 129–255
   repeat — the classic MacPaint encoding.
3. Use `ratio_permille` to decide per-block whether RLE or raw wins.
4. Combine with `stdlib/qgram` or `levenshtein` for fuzzy RLE
   comparison.
