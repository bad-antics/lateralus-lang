---
title: "stdlib.levenshtein Tutorial"
author: bad-antics
date: 2026-04-07
abstract: A practical guide to the stdlib.levenshtein module covering distance, bounded, similarity, damerau, and closest functions for fuzzy string matching and spell checking.
---

# stdlib.levenshtein Tutorial

The `stdlib.levenshtein` module provides five functions for measuring string similarity and finding fuzzy matches. This tutorial covers each function with practical examples.

## Import

```lateralus
import levenshtein
```

## 1. distance(a, b) — Classic Edit Distance

The `distance` function computes the Levenshtein edit distance using Wagner-Fischer dynamic programming. It runs in O(nm) time and O(min(n,m)) space.

```lateralus
let d1 = levenshtein_distance("kitten", "sitting")  // 3
let d2 = levenshtein_distance("flaw", "lawn")       // 2
let d3 = levenshtein_distance("abc", "abc")         // 0
let d4 = levenshtein_distance("", "abc")            // 3
```

**When to use:** General-purpose edit distance when you need the exact count of insertions, deletions, and substitutions.

## 2. bounded(a, b, k) — Bounded Edit Distance

The `bounded` function uses early-exit band DP to compute edit distance, but stops early if the distance exceeds `k`. Returns `k+1` when the distance is proven to exceed the bound.

```lateralus
let d1 = levenshtein_bounded("kitten", "sitting", 5)  // 3 (within bound)
let d2 = levenshtein_bounded("kitten", "sitting", 2)  // 3 (exceeds bound, returns k+1)
```

**When to use:** When you only care if strings are "close enough" — much faster than full distance for large strings with a small threshold.

## 3. similarity(a, b) — Normalized Similarity

The `similarity` function returns a float in [0, 1] where 1.0 means identical strings.

```lateralus
let s1 = levenshtein_similarity("hello", "hello")  // 1.0
let s2 = levenshtein_similarity("hello", "helo")   // 0.8
let s3 = levenshtein_similarity("abc", "xyz")      // 0.0
```

**When to use:** When you need a percentage-like score for ranking or thresholding matches.

## 4. damerau(a, b) — Damerau-Levenshtein Distance

The `damerau` function extends Levenshtein distance to treat transpositions (swapping adjacent characters) as a single edit.

```lateralus
let d1 = levenshtein_damerau("ca", "ac")  // 1 (transposition)
let d2 = levenshtein_distance("ca", "ac") // 2 (two substitutions)
```

**When to use:** Spell checking and typo correction where transpositions are common (e.g., "teh" → "the").

## 5. closest(query, candidates, max_dist) — Find Best Match

The `closest` function finds the best match from a list of candidates using bounded distance for efficiency.

```lateralus
let words = ["apple", "application", "apply", "banana", "band"]
let result = levenshtein_closest("appl", words, 3)
// result = [0, 1]  (index 0, distance 1)
```

**When to use:** Spell checkers, autocomplete, and fuzzy search where you need to find the closest match from a dictionary.

## Complete Example: Spell Checker

```lateralus
import levenshtein

fn spell_check(word: str, dictionary: list) {
    let result = levenshtein_closest(word, dictionary, 2)
    let idx = result[0]
    let dist = result[1]
    
    if dist == 0 {
        print(word + " is correct")
    } else if dist <= 2 {
        print("Did you mean: " + dictionary[idx] + "?")
    } else {
        print("No suggestions for: " + word)
    }
}

fn main() {
    let dict = ["hello", "world", "lateralus", "language"]
    
    spell_check("helo", dict)      // Did you mean: hello?
    spell_check("wrold", dict)     // Did you mean: world?
    spell_check("lateralus", dict) // lateralus is correct
    spell_check("xyz", dict)       // No suggestions for: xyz
}

main()
```

## Performance Tips

1. **Use `bounded` for filtering:** When checking many candidates, use `bounded` with a small threshold first, then `distance` only for close matches.

2. **Use `closest` for dictionaries:** The `closest` function is optimized for finding the best match from a list.

3. **Use `damerau` for typos:** If your use case involves transposition errors (common in typing), `damerau` gives better results than `distance`.

## Summary

| Function | Use Case | Complexity |
|----------|----------|------------|
| `distance` | Exact edit distance | O(nm) |
| `bounded` | "Close enough" checks | O(k·min(n,m)) |
| `similarity` | Ranking/thresholding | O(nm) |
| `damerau` | Transposition-aware | O(nm) |
| `closest` | Find best match | O(n·k·min(m,c)) |

For more examples, see `examples/levenshtein_tutorial.ltl` and `tests/stdlib_levenshtein_tutorial.ltl`.
