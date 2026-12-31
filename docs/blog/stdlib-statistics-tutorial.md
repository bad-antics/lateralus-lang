# Descriptive Statistics in Lateralus

`stdlib/statistics.ltl` implements descriptive statistics over a `Distribution`
of `DataPoint` values: mean, median, mode, variance, standard deviation,
percentiles, IQR, and z-scores. The compiler also ships the same computations
as built-in shims (`mean`, `median`, `variance`, `std_dev`, `percentile`,
`zscore`), so quick calculations need no import at all.

## The fixed vector

The canonical dataset for this tutorial is the eight-point sample
`[2, 4, 4, 4, 5, 5, 7, 9]`. Every value below is pinned in
`tests/stdlib_statistics_tutorial.ltl`, so a compiler change cannot silently
alter the results:

```lateralus
let d = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
assert mean(d) == 5.0        // sum 40 / 8
assert median(d) == 4.5      // even count: mean of 4 and 5
assert variance(d) == 4.0    // population variance
assert std_dev(d) == 2.0     // sqrt(4.0)
```

Because the variance is exactly `4.0`, the standard deviation is exactly
`2.0` — a convenient pair for hand-checking z-scores.

## Medians on even and odd counts

The median of an odd-length list is the middle element; for an even-length
list it is the mean of the two central elements:

```lateralus
assert median([1.0, 2.0, 3.0, 4.0, 5.0]) == 3.0
assert median([1.0, 2.0, 3.0, 4.0]) == 2.5
```

## Percentiles

`percentile(data, p)` interpolates the p-th percentile of the sample:

```lateralus
let d = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
assert percentile(d, 50) == 4.5   // 50th percentile = median
assert percentile(d, 25) == 4.0
```

The full `Statistics` module adds `calculate_iqr` (the spread between the
25th and 75th percentiles) and `calculate_z_scores`, which standardises each
point with `(x - mean) / std_dev`.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_statistics_tutorial.ltl
python -m lateralus_lang run examples/statistics_tutorial.ltl
```

The runnable example in `examples/statistics_tutorial.ltl` prints each pinned
value, and the test file in `tests/stdlib_statistics_tutorial.ltl` asserts
them so CI fails if any result drifts.
