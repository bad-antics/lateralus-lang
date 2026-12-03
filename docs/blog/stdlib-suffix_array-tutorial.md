# Suffix Arrays in Lateralus: stdlib/suffix_array.ltl

## 1. Introduction

A **suffix array** stores the starting indices of all suffixes of a
string in lexicographic order — compact (`O(n)` space) and the
foundation of the Burrows-Wheeler transform, suffix-tree-free
substring search, and LCP-interval algorithms. `stdlib/suffix_array.ltl`
implements construction, Kasai's LCP, binary-search lookup, and
longest-repeated-substring extraction.

## 2. The API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `build` | `(text) -> list` | suffix array | `O(n log² n)` doubling |
| `lcp` | `(text, sa) -> list` | LCP array | Kasai `O(n)`; `lcp[0]=0` |
| `search` | `(text, sa, pattern) -> int` | start index | `-1` absent, `""`→`0` |
| `longest_repeated` | `(text) -> str` | substring | `""` if none |

`lcp[i]` is the longest common prefix of `sa[i-1]` and `sa[i]` — the
adjacent-suffix LCP used by BWT and repeat detection.

## 3. Pinned Vectors

Verified against an independent Python reference
(`sorted(range(n), key=lambda i: t[i:])` + Kasai):

- `build("banana")` → `[5,3,1,0,4,2]` —
  `a < ana < anana < banana < na < nana`.
- `build("mississippi")` → `[10,7,4,1,0,9,8,6,3,5,2]` (classic).
- `lcp("banana", sa)` → `[0,1,3,0,0,2]`;
  `lcp("mississippi", sa)` → `[0,1,1,4,0,0,1,0,2,1,3]`.
- `search("banana", sa, "nana")` → `2`; `"xyz"` → `-1`; `""` → `0`.
- `longest_repeated("banana")` → `"ana"` (max LCP 3 at `sa[2]=1`);
  `longest_repeated("mississippi")` → `"issi"` (max LCP 4);
  `longest_repeated("abc")` → `""`.
- `build("")` → `[]`, `lcp("", [])` → `[]`,
  `longest_repeated("")` → `""`.

## 4. Runnable Example

`examples/suffix_array_tutorial.ltl` builds the `banana` SA, prints the
LCP array, binary-searches patterns, and extracts longest repeats —
run it with `lateralus run examples/suffix_array_tutorial.ltl`.

## 5. Exercises

1. Implement `count_occurrences(text, sa, pattern)` via lower/upper
   bound binary searches.
2. Write `bwt(text)` — last column of the sorted-rotation matrix from
   the SA.
3. Use `longest_repeated` for plagiarism/similarity pre-screening.
4. Implement prefix-doubling with counting sort (`O(n log n)`) and
   compare against `build`.
