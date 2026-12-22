# Iterators in Lateralus

`stdlib/iter.ltl` is an eager iterator toolkit: everything is a map with
`_type: "iter"` + a `source` list, transforms (`iter_map`, `iter_filter`,
`iter_take`, `iter_skip`) return new iterators, and consumers
(`collect`, `iter_sum`, `iter_count`, `iter_any`) drain them.

## The fixed vectors

```lateralus
let it = range_iter(0, 5)               //0,1,2,3,4
assert collect(it) == [0, 1, 2, 3, 4]
assert collect(iter_take(it, 3)) == [0, 1, 2]
assert collect(iter_filter(it, is_even)) == [0, 2, 4]
assert iter_sum(range_iter(1, 5)) == 10 //1+2+3+4
assert iter_count(it) == 5
assert iter_map(it, double) … → [0, 2, 4, 6, 8]
```

Eager ≠ slow for teaching: each step is a plain list operation you can
print. `collect` = `it["source"]` — the whole protocol is data.

## Pinned vectors

All shapes pinned in `tests/stdlib_iter_tutorial.ltl (inline-mirror
per #260; note module source uses `i += 1` compound assignment and `push`
reassignment — mirrored idiomatically here).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_iter_tutorial.ltl
python -m lateralus_lang run examples/iter_tutorial.ltl
```
