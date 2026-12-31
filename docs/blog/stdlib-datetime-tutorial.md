# Dates & Durations in Lateralus: stdlib/datetime.ltl

## 1. Introduction

`stdlib/datetime.ltl` implements calendar arithmetic in pure
Lateralus — leap-year rules, days-in-month, day-of-year, a Zeller
weekday calculation, ISO formatting, durations, and date arithmetic.
No system clock dependency except `now()`/`timestamp()`.

## 2. Value Shape

`date(y,m,d)` / `datetime(y,m,d,h,mi,s)` return a validated map:

```
{"year","month","day","hour","minute","second","ms"}
```

Constructors **throw `ValueError`** on out-of-range fields
(month 1–12, day valid for month/year, hour 0–23, minute/second
0–59).

## 3. The `stdlib/datetime.ltl` API

| Group | Functions |
|---|---|
| Now | `now`, `timestamp`, `timestamp_ms` |
| Constructors | `date`, `datetime` |
| Calendar | `is_leap_year`, `days_in_month`, `days_in_year`, `day_of_year`, `day_of_week`, `weekday_name`, `month_name` |
| Formatting | `format_date`, `format_datetime`, `format_time`, `format_iso8601` |
| Duration | `duration`, `duration_from_seconds`, `format_duration` |
| Arithmetic | `add_days`, `add_hours`, `diff_days`, `is_before`, `is_after`, `is_same_day` |

## 4. Pinned Edge-Case Vectors

- **Leap rules**: `is_leap_year(2000)` → true (÷400),
  `is_leap_year(1900)` → false (÷100 not 400), `2024` → true.
- **`day_of_week`** uses a Zeller variant returning `0=Mon..6=Sun`:
  `2024-01-01` → `0` (Monday), `2024-02-29` → `3` (Thursday),
  `2024-12-25` → `2` (Wednesday). `weekday_name(dow)` wraps `dow % 7`.
- **`add_days`** normalises across month/year boundaries including
  negatives: `2024-01-31 +1` → `2024-02-01`,
  `2024-02-28 +1` → `2024-02-29` (leap), `2024-12-31 +1` →
  `2025-01-01`, `2024-03-01 -1` → `2024-02-29`.
  The result hardcodes `"ms": 0`.
- **`add_hours`** carries overflow into `add_days`:
  `2024-01-01 23:30 +2h` → `2024-01-02 01:30`.
- **`diff_days` is approximate**: `year*365 + day_of_year` difference —
  it **ignores leap days**, so `2024-01-01 → 2025-01-01` returns
  `365` though 366 days elapsed. Don't use it for exact elapsed time.
- **Formatting** zero-pads: `format_date` → `YYYY-MM-DD`,
  `format_datetime` → `YYYY-MM-DDTHH:MM:SS`, `format_iso8601` appends
  `Z`; `format_duration` → `HH:MM:SS` (hours can exceed 24).

## 5. Runnable Example

`examples/datetime_tutorial.ltl` builds dates, checks calendar facts,
formats ISO output, and does day arithmetic — run it with
`lateralus run examples/datetime_tutorial.ltl`.

## 6. Exercises

1. Implement `add_months(dt, n)` clamping day-to-month-end.
2. Write `business_days_between(a, b)` skipping weekends via
   `day_of_week`.
3. Build `age_in_years(birth, today)` using `diff_days`-style math.
4. Add `parse_iso8601(s)` inverse of `format_iso8601`.
