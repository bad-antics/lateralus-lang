# stdlib.datetime: Leap Years and Date Arithmetic

This tutorial shows how to validate calendar dates and move across month and
year boundaries using `stdlib.datetime`, **without reading the current clock**.
Every input is a fixed literal, so the output is fully reproducible.

> Note to reviewers: confirm the function names below (`is_leap_year`,
> `days_in_month`, `add_days`) against the current `stdlib.datetime` module and
> regenerate the "Expected output" block with the run command before merging.

## 1. The leap-year rule

A year is a leap year in the Gregorian calendar when:

1. it is divisible by 4, **and**
2. it is not divisible by 100, **unless**
3. it is also divisible by 400.

That is why 1900 is **not** a leap year but 2000 **is**.

## 2. February 1900 vs. February 2000

```lateralus
use stdlib.datetime

fn main() {
    let years = [1900, 2000]

    for y in years {
        let leap = datetime.is_leap_year(y)
        let feb = datetime.days_in_month(y, 2)
        println("year " ++ to_string(y) ++ " leap=" ++ to_string(leap) ++ " feb_days=" ++ to_string(feb))
    }
}
```

## 3. Rolling across month and year boundaries with `add_days`

```lateralus
use stdlib.datetime

fn show(label, d) {
    println(label ++ " -> " ++ to_string(d.year) ++ "-" ++ to_string(d.month) ++ "-" ++ to_string(d.day))
}

fn main() {
    -- Month boundary in a leap year: Feb 28 + 1 day
    show("2000-02-28 + 1", datetime.add_days(datetime.date(2000, 2, 28), 1))

    -- Month boundary in a non-leap century year: Feb 28 + 1 day
    show("1900-02-28 + 1", datetime.add_days(datetime.date(1900, 2, 28), 1))

    -- Year boundary: Dec 31 + 1 day
    show("1999-12-31 + 1", datetime.add_days(datetime.date(1999, 12, 31), 1))
}
```

## 4. Running it

```sh
lateralus run docs/tutorials/examples/datetime_leap_years.ltl
```

## 5. Expected output

Pinned values derived from Gregorian rules (regenerate and diff against actual
output before merge):

```
year 1900 leap=false feb_days=28
year 2000 leap=true feb_days=29
2000-02-28 + 1 -> 2000-2-29
1900-02-28 + 1 -> 1900-3-1
1999-12-31 + 1 -> 2000-1-1
```

## 6. Takeaways

- Validate with `is_leap_year` / `days_in_month` instead of hard-coding 28/29.
- `add_days` handles month and year rollover, including the century-year leap
  exception.
- Use fixed dates in tests and docs so results never depend on the wall clock.