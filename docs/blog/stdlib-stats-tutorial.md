# Descriptive Statistics in Lateralus: stdlib/stats.ltl

## 1. Introduction

`stdlib/stats.ltl` implements the core descriptive-statistics
catalog in pure Lateralus: central tendency, spread, quantiles,
covariance/correlation/regression, and normalization transforms.
All functions operate on numeric lists and return floats where
division is involved.

## 2. The `stdlib/stats.ltl` API

| Group | Functions |
|---|---|
| Central tendency | `mean`, `median`, `mode` |
| Spread | `variance`, `stddev`, `range_val` |
| Quantiles | `percentile`, `quartiles`, `iqr` |
| Relationships | `covariance`, `correlation`, `linear_regression` |
| Transforms | `zscore`, `min_max_normalize` |

## 3. Pinned Edge-Case Vectors

- **`median`**: odd `n` → middle element; even `n` → mean of the
  two middle values (`[1,2,3,4]` → `2.5`). Input is sorted internally.
- **`mode`** returns the **first** value achieving the maximum count
  (strictly-greater comparison while scanning in input order):
  `mode([1,2,2,3,3])` → `2`, `mode([9,8,7])` → `9` (all tie → first).
  Throws `ValueError` on empty input.
- **`variance`/`stddev`/`covariance`** are **sample** statistics —
  denominator `n-1`, not `n`. `variance([1,2,3])` → `1.0`.
- **`percentile(data, p)`** sorts then linearly interpolates on index
  `(p/100)*(n-1)`: `[1,2,3,4]` p50 → `2.5`, p0 → `1`, p100 → `4`.
- **`quartiles`** = `[p25, p50, p75]`; `[1,2,3,4]` → `[1.75, 2.5, 3.25]`,
  `iqr` = `q3 - q1` = `1.5`.
- **`correlation`** returns `0.0` when either input has ~zero
  variance (`< 1e-12`) instead of dividing by zero.
  `correlation([1,2,3],[6,4,2])` → `-1.0`.
- **`linear_regression`** returns `[slope, intercept]`:
  `[1,2,3,4]` vs `[3,5,7,9]` → slope `2.0`, intercept `1.0`.
- **`zscore`** throws `ValueError` on zero stddev;
  `min_max_normalize` throws on constant data (`range < 1e-12`).

## 4. Runnable Example

`examples/stats_tutorial.ltl` summarizes a dataset, correlates
`y = 2x + 1` pairs, fits a regression line, and normalizes — run with
`lateralus run examples/stats_tutorial.ltl`.

## 5. Exercises

1. Add `population_variance` (denominator `n`) alongside the sample
   version.
2. Implement `moving_average(data, window)`.
3. Write `spearman_rank_correlation` using ranks + `correlation`.
4. Add `describe(data)` returning a summary map.
