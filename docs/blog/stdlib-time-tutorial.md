# Time in Lateralus

`stdlib/time.tl` wraps clocks and calendars: `now`, `perf_counter`,
`sleep`, `format_iso`, `format_date`, `elapsed_ms`. The wall-clock functions
are inherently un-pinnable — so this tutorial pins the *pure* half:
elapsed-time arithmetic and the civil-date conversion.

## The fixed vectors

```lateralus
// elapsed_ms = (end - start) *1000 — exact float math
assert (101.75 - 100.5) * 1000.0 == 1250.0

// civil-from-days (Hinnant) — epoch conversions:
assert format_date(0.0) == "1970-1-1"         // Unix epoch
assert format_date(86400.0) == "1970-1-2"     // +1 day
assert format_date(1700000000.0) == "2023-11-14"
```

`format_date` uses the era-based `civil_from_days` algorithm — no tables, no
leap-year special cases, pure integer arithmetic. All four vectors are
pinned in `tests/stdlib_time_tutorial.ltl` (inline-mirror per runner gap
#260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_time_tutorial.ltl
python -m lateralus_lang run examples/time_tutorial.ltl
```
