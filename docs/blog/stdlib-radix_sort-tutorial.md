# Radix & Counting Sorts in Lateralus: stdlib/radix_sort.ltl

## 1. Introduction

Comparison sorts are `O(n log n)`; non-comparison sorts can do better
when the key space is bounded. `stdlib/radix_sort.ltl` provides four:
`counting_sort` for small-range integers, LSD byte radix for `u32`/`u64`,
a sign-flip variant for `i32`, and an MSD character-bucket sort for
strings. All are **stable** and avoid per-pair comparator calls.

## 2. Algorithms

- **`counting_sort(xs, k)`** — histogram values `0..k`, then emit each
  value with its multiplicity. `O(n + k)`; requires `k >= max(xs)`.
- **`radix_sort_u32` / `radix_sort_u64`** — least-significant-digit
  first: stable bucket passes on bytes 0, 8, 16, (24,) … 56. Four
  passes for u32, eight for u64.
- **`radix_sort_i32`** — flips the sign bit (`x ^ 0x80000000`) so
  signed order maps onto unsigned order, sorts as u32, then unflips
  and restores negatives via `v - 2^32`.
- **`radix_sort_str`** — most-significant-digit first: at each depth,
  strings that *end* go to bucket 0 (emitted first), byte value `b`
  goes to bucket `b+1`; buckets recurse at `depth+1`.

## 3. The `stdlib/radix_sort.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `counting_sort` | `(xs, k) -> list` | sorted | nonneg ints, `k >= max` |
| `radix_sort_u32` | `(xs) -> list` | sorted | 4 LSD byte passes |
| `radix_sort_u64` | `(xs) -> list` | sorted | 8 LSD byte passes |
| `radix_sort_i32` | `(xs) -> list` | sorted | sign-bit flip |
| `radix_sort_str` | `(xs) -> list` | sorted | MSD byte buckets |

## 4. Pinned Edge-Case Vectors

- `counting_sort([3,1,2,1],4)` → `[1,1,2,3]` — output covers `0..k`
  with multiplicities; `[]` → `[]`.
- `radix_sort_u32([65536,256,16777216,1,0])` →
  `[0,1,256,65536,16777216]` — exercises all four byte lanes.
- `radix_sort_u64` sorts `2^40`/`2^48` correctly — values beyond 32
  bits need the upper passes.
- `radix_sort_i32([-2147483648,…,2147483647])` — the full signed
  range sorts correctly, extremes included.
- `radix_sort_str` emits **prefix-shorter strings first**:
  `["applet","apple","app"]` → `["app","apple","applet"]` — `"app"`
  ends at depth 3 and lands in bucket 0 before the longer strings
  recurse. `""` sorts before everything.
- All sorts are stable — equal keys keep input order (invisible for
  ints/strings, relevant for decorated keys).

## 5. Runnable Example

`examples/radix_sort_tutorial.ltl` demos each sort with boundary
values — run it with `lateralus run examples/radix_sort_tutorial.ltl`.

## 6. Exercises

1. Implement `radix_sort_f32` by mapping floats through their IEEE-754
   bit pattern with a sign transform.
2. Use `counting_sort` for a histogram: `counting_sort` then diff
   adjacent runs.
3. Sort records by a numeric key: decorate-sort-undecorate with
   `radix_sort_u32` on the key.
4. Benchmark `radix_sort_str` vs a comparison sort on 10k words.
