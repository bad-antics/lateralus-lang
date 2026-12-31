# Prometheus Metrics in Lateralus

`stdlib/metrics.ltl` is a tiny Prometheus client: `new_registry`,
`register_counter`/`register_gauge`/`register_histogram`, writes via
`inc`/`set_value`/`observe`, and `render_prometheus` emits the text
exposition format.

## The fixed vectors

```lateralus
let reg = new_registry()
register_counter(reg, "http_requests_total", "Total requests")
inc(reg, "http_requests_total", {}, 1.0)
inc(reg, "http_requests_total", {}, 2.0)
let out = render_prometheus(reg)
// pinned lines:
//   # HELP http_requests_total Total requests
//   # TYPE http_requests_total counter
//   http_requests_total 3.0

let g = new_registry()
register_gauge(reg, "queue_depth", "Jobs waiting")
set_value(reg, "queue_depth", {}, 7.5)
// → queue_depth 7.5
```

Series are fingerprinted by sorted label keys (`k=v,k=v`), so
`{job="api"}` and `{job="api"}` share one series. Histograms render
cumulative `_bucket` lines + `_sum` + `_count`.

## Pinned vectors

HELP/TYPE/value lines pinned in `tests/stdlib_metrics_tutorial.ltl`
(inline-mirror per #260; empty-label case → no `{}` in output).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_metrics_tutorial.ltl
python -m lateralus_lang run examples/metrics_tutorial.ltl
```
