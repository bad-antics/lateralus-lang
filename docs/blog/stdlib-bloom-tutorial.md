# Bloom Filters in Lateralus: stdlib/bloom.ltl

## 1. Introduction

A Bloom filter answers membership queries in `O(k)` with **no false
negatives**: if `contains_key` says no, the key was definitely never
added; if it says yes, the key is *probably* present. The trade is a
small false-positive rate in exchange for massive space savings —
ideal for caches, spell-checkers, and pre-filtering expensive lookups.
`stdlib/bloom.ltl` implements the classical bit-array filter with
double hashing on FNV-1a.

## 2. How It Works

- `new_filter(m, k)` allocates `ceil(m/32)` 32-bit words — a bit array
  of `m` bits and `k` hash functions.
- `hash_positions` derives all `k` positions from **two** FNV-1a
  hashes: `pos_i = (h1 + i·h2) mod m`, with `h2` forced odd.
- `add` sets all `k` bits; `contains_key` returns true iff **all** `k`
  bits are set.
- `count` tracks insertions (it counts `add` calls, not distinct
  keys).

## 3. The `stdlib/bloom.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new_filter` | `(m, k) -> map` | filter | `ceil(m/32)` zero words |
| `optimal_params` | `(n, fp_per_1000) -> list` | `[m, k]` | approx. sizing |
| `hash_positions` | `(f, key) -> list` | `[pos…]` | FNV-1a double hash |
| `bit_set` / `bit_test` | `(bits, pos)` | list / bool | word = `pos/32` |
| `add` | `(f, key)` | — | mutates in place |
| `contains_key` | `(f, key) -> bool` | membership | maybe / definitely-not |
| `popcount` | `(bits) -> int` | set bits | |
| `fill_ppt` | `(f) -> int` | parts-per-1000 | `popcount*1000/m` |
| `union` / `intersect` | `(a, b) -> map` | filter | `nil` if m or k differ |

## 4. Pinned Edge-Case Vectors

- **Word packing**: `new_filter(64,3)` → `bits = [0,0]`;
  `new_filter(33,1)` → `[0,0]` (33 bits need 2 words);
  `new_filter(32,1)` → `[0]`.
- **`optimal_params`**: `(100, 10)` → `[800, 8]`; `(100, 1)` →
  `[1100, 11]`; `(0, 10)` clamps `n` to 1 → `[8, 8]`; `(100, 0)`
  clamps fp to 1 → `[1100, 11]`.
- **Bit addressing**: `bit_set([0], 31)` → `[2147483648]` (top bit of
  word 0); `bit_set([0,0], 40)` sets bit 8 of word 1 → `bits[1] == 256`.
- **m = 1 total collision**: every hash position is `0 mod 1`, so after
  a single `add`, `contains_key` returns true for **any** key — a
  guaranteed false positive by construction.
- **No false negatives**: every added key is always contained.
- **`add` counts calls**, not distinct keys — adding `"x"` twice gives
  `count == 2`.
- **`union`/`intersect` require identical `m` and `k`** — mismatched
  params return `nil`.
- **`intersect` count quirk**: the result's `count` stays `0` —
  `intersect` builds via `new_filter` and never sets it (unlike
  `union`, which sums counts).
- **`fill_ppt`** = `popcount(bits) * 1000 / m` — parts-per-thousand,
  `0` on an empty filter.

## 5. Runnable Example

`examples/bloom_tutorial.ltl` sizes a filter with `optimal_params`,
adds keys, probes membership, demonstrates the `m=1` collision edge,
and exercises `union` — run it with
`lateralus run examples/bloom_tutorial.ltl`.

## 6. Exercises

1. Implement `bloom_count_distinct_estimate(f)` — the fill ratio
   bounds how many distinct keys were likely inserted.
2. Write a two-level cache: Bloom filter in front, real map behind —
   `contains_key` false → skip the map entirely.
3. Use `union` to merge per-shard filters in a distributed index.
4. Compute the actual false-positive rate empirically over random keys.
