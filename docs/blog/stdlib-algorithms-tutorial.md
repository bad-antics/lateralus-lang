# Classic Algorithms in Lateralus

`stdlib/algorithms.tl` is the CS-textbook module: `bubble_sort`,
`insertion_sort`, `merge_sort`, `binary_search`, `linear_search`,
`find_min_index`, `find_max_index`. The compiler also ships `sort`,
`unique`, `first`, and `last` as built-in shims.

## The fixed vectors

```lateralus
assert sort([3, 1, 2]) == [1, 2, 3]
assert unique([1, 1, 2, 2, 3]) == [1, 2, 3]
assert first([7, 8, 9]) == 7
assert last([7, 8, 9]) == 9
```

`tests/stdlib_algorithms_tutorial.ltl` pins the shim outputs plus an
inlined `binary_search` mirror (per runner gap #260): on the sorted array
`[1, 3, 5, 7, 9]` it must return index `2` for target `5` and `-1` for `4`.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_algorithms_tutorial.ltl
python -m lateralus_lang run examples/algorithms_tutorial.ltl
```
