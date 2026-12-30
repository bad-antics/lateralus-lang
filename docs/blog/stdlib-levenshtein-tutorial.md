# stdlib.levenshtein tutorial

Edit distance measures how many single-character insertions, deletions, or
substitutions turn one string into another. It powers spell-checkers, fuzzy
search, and "did you mean?" suggestions. Lateralus ships it in
`stdlib/levenshtein.ltl` with four public functions:

| Function | Returns | Notes |
| --- | --- | --- |
| `distance(a, b)` | `int` | Classic Wagner-Fischer DP, O(n*m) time |
| `bounded(a, b, k)` | `int` | Early-exit variant; returns `k + 1` once the distance is proven to exceed `k` |
| `similarity(a, b)` | `float` | `1.0 - distance / max(len(a), len(b))`, in [0, 1] |
| `damerau(a, b)` | `int` | Like `distance`, plus adjacent transposition as one edit |

## distance

```lateralus
distance("kitten", "sitting")   // 3: k->s, e->i, insert g
distance("flaw", "lawn")        // 2: delete f, insert n
distance("", "abc")             // 3: insert every character
distance("abc", "abc")          // 0: identical strings
distance("saturday", "sunday")  // 3
distance("intention", "execution") // 5
```

The implementation keeps only two DP rows, so memory is O(min(n, m)).
Use it when you need the exact distance for short strings such as words,
identifiers, or file names.

## bounded

When you only care whether two strings are within a small threshold, pass
that threshold as `k`. As soon as a whole DP row exceeds `k`, the function
stops and returns `k + 1`:

```lateralus
bounded("kitten", "sitting", 3)  // 3: exact distance, within bound
bounded("kitten", "sitting", 1)  // 2 (= k + 1): distance exceeds 1
bounded("abc", "abc", 0)         // 0
bounded("abc", "abd", 0)         // 1 (= k + 1): not identical
```

Note the sentinel is `k + 1`, not `-1`: test with `bounded(a, b, k) <= k`
to check "within k edits". This is the right tool for filtering a large
candidate list, e.g. dictionary words within 2 edits of a typo.

## similarity

`similarity` normalises the distance by the longer length, giving a score
that is easier to threshold across different string lengths:

```lateralus
similarity("abc", "abc")  // 1.0: identical
similarity("abc", "xyz")  // 0.0: nothing in common
similarity("", "")        // 1.0: both empty
```

## damerau

`damerau` also counts swapping two adjacent characters as a single edit,
which matches how people actually mistype:

```lateralus
damerau("ab", "ba")    // 1: one transposition (distance would give 2)
damerau("abc", "acb")  // 1: swap b and c
```

## Putting it together

A minimal "did you mean?" check combines `bounded` for fast rejection
with `distance` for ranking the survivors:

```lateralus
fn close_enough(a: str, b: str) -> bool {
    return bounded(a, b, 2) <= 2
}
```

See `examples/levenshtein_tutorial.ltl` for a runnable example and
`tests/stdlib_levenshtein_tutorial.ltl` for 19 pinned test vectors
(passed 19, failed 0). Because cross-file imports are not resolved by the
checker yet (#260), the example and tests inline-mirror the functions from
`stdlib/levenshtein.ltl`.
