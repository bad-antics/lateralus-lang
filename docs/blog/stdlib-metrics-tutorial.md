# Prometheus-Style Metrics in Lateralus: stdlib/metrics.ltl

## 1. Introduction

`stdlib/metrics.ltl` implements an in-memory metrics registry that
renders the **Prometheus text-exposition format**: `# HELP`/`# TYPE`
headers, labeled series, and cumulative histogram buckets with `le`
labels plus `_sum`/`_count`.

## 2. The `stdlib/metrics.ltl` API

| Group | Functions |
|---|---|
| Registry | `new_registry`, `register_counter`, `register_gauge`, `register_histogram`, `ensure_family` |
| Writes | `inc`, `set_value`, `observe`, `touch` |
| Labels | `fingerprint`, `labels_fmt`, `merge_label` |
| Output | `render_prometheus` |

## 3. Pinned Edge-Case Vectors

- **`new_registry`** → `{families: {}}`; rendering it yields `""`.
- **`ensure_family`** is idempotent — re-registering a name keeps the
  original help/kind/buckets.
- **`inc(reg,name,labels,by)`** accumulates onto the series value;
  `set_value` overwrites. Both auto-create the series via `touch`
  (`value=0.0, count=0, sum=0.0, bucket_counts=[]`).
- **`observe`** increments `count`/`sum` and places the sample in the
  **first** bucket with `v <= bucket[i]`; if none fits, the overflow
  slot (`bucket_counts[len(buckets)]`) is used. `bucket_counts` is
  allocated lazily on first observe as `len(buckets)+1` zeros.
  Example: buckets `[10,20]`, samples `15, 5, 99` → `[1,1,1]`,
  `count=3`, `sum=119.0`.
- **`fingerprint(labels)`** sorts label keys → `"a=1,b=2"` regardless
  of insertion order — this is the series map key.
- **`labels_fmt`** emits `{k="v",…}` or `""` for empty labels;
  iteration order follows `keys()` (not guaranteed sorted — pin
  single-label or order-agnostic assertions).
- **`merge_label(labels,k,v)`** copies the map, sets/overwrites `k`,
  and formats — used to append `le="…"` on histogram buckets.
- **`render_prometheus`** emits per family: optional `# HELP` (only
  when help non-empty), `# TYPE name kind`, then per series:
  counters/gauges → `name{labels} value`; histograms → cumulative
  `name_bucket{…,le="b"} cum` for each bucket, a final
  `le="+Inf"` line, then `name_sum` and `name_count`.

## 4. Runnable Example

`examples/metrics_tutorial.ltl` registers counter/gauge/histogram,
records samples, and prints the full exposition — run with
`lateralus run examples/metrics_tutorial.ltl`.

## 5. Exercises

1. Add `summary` support (`_quantile` lines) alongside histograms.
2. Implement `reset(reg, name)` clearing series but keeping family.
3. Add label-value escaping for `"`/`\\`/`\n` per Prometheus spec.
4. Write `push_gateway(reg, url)` HTTP POST of the exposition.
