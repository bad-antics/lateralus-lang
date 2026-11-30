# Exploring the `stdlib.set` Module: Deterministic Sets in Lateralus

Welcome to another installment of the Lateralus core library deep-dives. Today we examine `stdlib.set`, our zero-dependency, deterministic set implementation.

In Lateralus, sets are much more than thin wrappers around hash maps. Because Lateralus places a high premium on deterministic execution and reproducibility (especially in embedded, science, and security pipelines), **sets are represented as sorted, deduplicated lists**.

## Core Semantics

1. **Deduplication**: Inserting duplicate elements automatically collapses them.
2. **Deterministic Ordering**: Elements are maintained in sorted order. This ensures that two sets with identical members produce the exact same byte representation and iteration order across platforms and runs.
3. **Pure & Pipeline-Friendly**: All set operations (`add`, `union`, `intersect`, `difference`, `contains`) are pure functions designed to fit naturally into Lateralus pipelines (`|>`).

## Quick Usage

Here is a quick taste of how `stdlib.set` works in practice:

```ltl
import stdlib.set

let a = set.from_list([5, 1, 3, 3, 2])
// a evaluates to [1, 2, 3, 5]

let b = set.from_list([3, 4, 5, 6])
// b evaluates to [3, 4, 5, 6]

let u = set.union(a, b)
// u evaluates to [1, 2, 3, 4, 5, 6]
```

Check out `examples/stdlib_set_demo.ltl` for a runnable example and `tests/test_stdlib_set_vectors.py` for the complete set of pinned semantic test vectors!