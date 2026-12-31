# Calendar Math in Lateralus

`stdlib/datetime.ltl` answers calendar questions without a clock: leap
years, month lengths, day-of-year, and day-of-week (Zeller-style).

## The fixed vectors

```lateralus
assert is_leap_year(2024) && not is_leap_year(2100) && is_leap_year(2000)
assert days_in_month(2024, 2) == 29      // leap February
assert days_in_month(2026, 2) == 28
assert days_in_year(2024) == 366
assert day_of_year(2026, 12, 17) == 351
assert day_of_week(2026, 12, 17) == 3    // 0=Monday … 3=Thursday
assert weekday_name(3) == "Thursday"
```

The leap rule is the full Gregorian test: divisible by400 → leap,
divisible by100 → not, divisible by4 → leap (2000 ✓,2100 ✗,2024 ✓).

## Pinned vectors

All seven shapes pinned in `tests/stdlib_datetime_tutorial.ltl`
(inline-mirror per #260; `idiv` where the module's `/` would go float).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_datetime_tutorial.ltl
python -m lateralus_lang run examples/datetime_tutorial.ltl
```
