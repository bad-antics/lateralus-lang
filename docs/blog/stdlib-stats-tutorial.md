# Quick Stats in Lateralus

`stdlib/stats.ltl` is the compact descriptive-stats module: `mean`, `median`,
`mode`, `variance`, `stddev`, `range_val`, `percentile`. The compiler ships
`mean`, `median`, `variance`, `std_dev`, and `percentile` as built-in shims.

## The fixed vector

The eight-point sample `[2, 4, 4, 4, 5, 5, 7, 9]` again:

```lateralus
let d = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
assert mean(d) == 5.0
assert median(d) == 4.5
assert variance(d) == 4.0
assert percentile(d, 25) == 4.0
```

`range_val` = max − min = `9 − 2 = 7` on the same sample. All values are
pinned in `tests/stdlib_stats_tutorial.ltl`.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_stats_tutorial.ltl
python -m lateralus_lang run examples/stats_tutorial.ltl
```
