# Edit Distance in Lateralus: Levenshtein, Bounded Search, and Damerau

## 1. Introduction

"How different are these two strings?" is one of the oldest questions in
text processing — and one of the most useful. Spell-checkers rank
suggestions by it, dedup pipelines merge near-duplicate records with it,
fuzzy search finds `kitten` when you type `sitting`, and bioinformatics
aligns DNA sequences with its weighted cousins.

Lateralus ships three variants in `stdlib/levenshtein.ltl`:

- `distance(a, b)` — the classic Levenshtein distance (insert, delete,
  substitute; each costs 1).
- `bounded(a, b, k)` — a banded variant that proves "distance > k"
  early, for threshold checks like `is this within 2 edits?`.
- `similarity(a, b)` — a normalised `0.0..1.0` score.
- `damerau(a, b)` — Damerau-Levenshtein, where an adjacent transposition
  (`ab` → `ba`) costs a single edit instead of two.

## 2. The Algorithm

### Classic Levenshtein — Wagner-Fischer DP

Build a `(n+1) × (m+1)` table where `D[i][j]` is the distance between the
first `i` characters of `a` and the first `j` characters of `b`:

```
D[i][0] = i        D[0][j] = j
D[i][j] = min( D[i-1][j] + 1,          // deletion
               D[i][j-1] + 1,          // insertion
               D[i-1][j-1] + cost )    // substitution (cost 0 if equal)
```

The implementation keeps only two rows (`prev`, `curr`), so space is
`O(min(n,m))` while time stays `O(n·m)`. It also swaps `a`/`b` up front so
the working row is always the shorter string.

### Bounded variant

`bounded(a, b, k)` adds two shortcuts:

1. If `|len(a) − len(b)| > k`, the distance cannot be ≤ k — return `k+1`
   immediately.
2. After each DP row, if the row minimum exceeds `k`, no completion can
   come back under the bound — return `k+1`.

The contract: **returns the true distance when it is ≤ k, otherwise
`k+1`.** Callers write `bounded(a, b, 2) <= 2` for a threshold check.

### Damerau transposition

The optimal-string-alignment variant adds one recurrence term: when the
last two characters of both prefixes are each other's mirror image
(`a[p-1] == b[q-2]` and `a[p-2] == b[q-1]`), a single transposition is
allowed at cost `dp[p-2][q-2] + 1`. It needs the full matrix — no row
compression — because `p-2` is two rows back.

## 3. The `stdlib/levenshtein.ltl` API

| Function | Signature | Returns |
| :--- | :--- | :--- |
| `levenshtein_distance` | `(a, b) -> int` | Edit distance, `O(n·m)` time, `O(min(n,m))` space |
| `levenshtein_bounded` | `(a, b, k) -> int` | True distance if ≤ k, else `k+1` |
| `levenshtein_similarity` | `(a, b) -> float` | `1 − d/max(len)` in `[0,1]`; both empty → `1.0` |
| `levenshtein_damerau` | `(a, b) -> int` | Distance with adjacent transpositions |

## 4. Pinned Vectors

`tests/stdlib_levenshtein_tutorial.ltl` pins the canonical textbook
examples plus edge cases, each verified against an independent Python
reference implementation of Wagner-Fischer and OSA-Damerau.

| Pair | `distance` | `damerau` | Notes |
| :--- | :--- | :--- | :--- |
| `kitten` / `sitting` | 3 | 3 | The Wikipedia canonical example |
| `saturday` / `sunday` | 3 | 3 | Two deletions + one substitution |
| `gumbo` / `gambol` | 2 | 2 | Metathesis-friendly but still 2 plain edits |
| `flaw` / `lawn` | 2 | 2 | Transposition across a vowel swap |
| `intention` / `execution` | 5 | 5 | Longer pair for bounded early-exit |
| `ab` / `ba` | 2 | **1** | Adjacent transposition = one Damerau edit |
| `abcd` / `abdc` | 2 | **1** | Same, mid-string |
| `a cat` / `an act` | 3 | **2** | Phrase-level transposition |
| `""` / `""` | 0 | 0 | Empty/empty |
| `"abc"` / `""` | 3 | 3 | Empty/non-empty degenerates to length |

`similarity` is pinned by range checks (`kitten`/`sitting` → ≈ 0.571)
and exact endpoints (identical → `1.0`, empty vs non-empty → `0.0`).

## 5. Running the Example

`examples/levenshtein_tutorial.ltl` walks the four functions on real
inputs — canonical pairs, a threshold check via `bounded`, a similarity
score, and the `ab`/`ba` transposition demo:

```shell
$ python -m lateralus_lang check examples/levenshtein_tutorial.ltl
✓ examples/levenshtein_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_levenshtein_tutorial.ltl
✓ tests/stdlib_levenshtein_tutorial.ltl: OK
```

## 6. Going Further

- For "is this within k edits?" hot paths (spam filters, dedup joins),
  always reach for `bounded` first — it exits as soon as the band proves
  the bound impossible.
- `damerau` costs `O(n·m)` memory for the full matrix; on long strings
  prefer `distance` unless transpositions actually occur in your data.
- Pair `similarity` with a length pre-filter: strings whose lengths
  differ by more than your threshold can never pass.
