# Tutorial: `stdlib.datetime` — Leap Years and Date Arithmetic

This tutorial explains how to validate dates, determine leap years, and perform robust date arithmetic (such as adding days across month and year boundaries) using Lateralus without relying on the system clock.

## 1. Leap Year Rules & Date Validation

A year is a leap year in the Gregorian calendar if:
1. It is divisible by 4, but **not** by 100, **unless**
2. It is also divisible by 400.

This means **1900 was not a leap year**, whereas **2000 was a leap year**.

### Runnable Example (`examples/datetime_tutorial.ltl`)

```lateralus
import stdlib.datetime

fn main() {
    print("--- 1. Leap Year Checks ---")
    let y1900 = 1900
    let y2000 = 2000
    let y2024 = 2024

    print(format!("Is {} a leap year? {}", y1900, datetime.is_leap_year(y1900)))
    print(format!("Is {} a leap year? {}", y2000, datetime.is_leap_year(y2000)))
    print(format!("Is {} a leap year? {}", y2024, datetime.is_leap_year(y2024)))

    print("\n--- 2. Date Validation ---")
    let d1 = datetime.Date(2000, 2, 29)
    let d2 = datetime.Date(1900, 2, 29)

    print(format!("Date 2000-02-29 valid? {}", datetime.is_valid_date(d1)))
    print(format!("Date 1900-02-29 valid? {}", datetime.is_valid_date(d2)))

    print("\n--- 3. Date Arithmetic across Boundaries ---")
    let start = datetime.Date(2023, 12, 25)
    print(format!("Start date: {}", start))

    let future = datetime.add_days(start, 10)
    print(format!("After adding 10 days: {}", future))

    let leap_start = datetime.Date(2024, 2, 25)
    let leap_future = datetime.add_days(leap_start, 5)
    print(format!("Leap start 2024-02-25 + 5 days: {}", leap_future))
}
```

## 2. Run Command & Pinned Output

Execute the tutorial script via the Lateralus CLI:

```bash
ltl run examples/datetime_tutorial.ltl
```

### Observed Output

```text
--- 1. Leap Year Checks ---
Is 1900 a leap year? false
Is 2000 a leap year? true
Is 2024 a leap year? true

--- 2. Date Validation ---
Date 2000-02-29 valid? true
Date 1900-02-29 valid? false

--- 3. Date Arithmetic across Boundaries ---
Start date: 2023-12-25
After adding 10 days: 2024-01-04
Leap start 2024-02-25 + 5 days: 2024-03-01
```