# Tutorial: Using `stdlib.levenshtein` in Lateralus

The `stdlib.levenshtein` module provides fast, pipeline-native string distance and similarity metrics using the Levenshtein distance algorithm. This tutorial covers basic distance calculations, similarity ratios, and common use cases such as fuzzy search and spell-checking.

## Overview

The Levenshtein distance between two words is the minimum number of single-character edits (insertions, deletions, or substitutions) required to change one word into the other.

## Importing the Module

To use `stdlib.levenshtein`, import it in your Lateralus source files:

```lateralus
use stdlib::levenshtein
```

---

## 1. Computing Distance

Use `levenshtein.distance(a, b)` to get the exact integer edit distance between two strings.

```lateralus
use stdlib::levenshtein

fn main() {
    let word1 = "kitten"
    let word2 = "sitting"

    let dist = levenshtein.distance(word1, word2)
    print("Levenshtein distance between {word1} and {word2} is {dist}")
    // Output: 3
}
```

---

## 2. Computing Similarity Ratios

If you need a normalized score between `0.0` (completely different) and `1.0` (identical), use `levenshtein.ratio(a, b)`.

```lateralus
use stdlib::levenshtein

fn main() {
    let score = "lateralus" |> levenshtein.ratio("lateral")
    print("Similarity score: {score}")
}
```

---

## 3. Practical Example: Fuzzy Search & Spell Checking

Pipelines make it easy to filter and rank a list of candidate strings against user input by finding the minimum distance or highest similarity ratio.

```lateralus
use stdlib::levenshtein

fn find_closest_match(query: String, candidates: List[String]) -> String {
    candidates
        | map(c => (c, levenshtein.distance(query, c)))
        | reduce((best, current) => current.1 < best.1 ? current : best)
        | .0
}

fn main() {
    let dictionary = ["compiler", "compute", "constant", "container", "context"]
    let user_input = "compilr"

    let match = find_closest_match(user_input, dictionary)
    print("Did you mean: {match}?")
    // Output: Did you mean: compiler?
}
```

## Summary

- Use `levenshtein.distance(a, b)` for raw edit counts.
- Use `levenshtein.ratio(a, b)` for normalized similarity.
- Combine with pipeline operators (`|>`, `map`, `reduce`) for idiomatic fuzzy searching in Lateralus.