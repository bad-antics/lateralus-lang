# Tutorial: Date and Time Manipulation with `stdlib.calendar`

The `calendar` standard library module provides robust types and functions for working with dates, times, durations, time zones, and recurrence schedules. In Lateralus, `calendar` is fully integrated with pipeline operators (`|>`), making date transformations clean, readable, and functional.

---

## 1. Importing the Module

To use the calendar module, bring it into your scope using `use`:

```lateralus
use stdlib::calendar;
use stdlib::io;
```

---

## 2. Working with Dates and Times

### Creating Date Instances
You can construct a specific date using `calendar::date(year, month, day)`:

```lateralus
fn main() {
    let independence_day = calendar::date(2026, 7, 4);
    io::println("Independence Day: {independence_day |> calendar::to_string}");
}
```

### Adding and Subtracting Durations
Durations represent spans of time. Use `calendar::duration` to specify days, hours, or minutes, and combine them using pipeline operators:

```lateralus
fn main() {
    let today = calendar::today();
    
    // Add 30 days using a pipeline transformation
    let deadline = today 
        |> calendar::add(calendar::duration(days: 30));

    io::println("Deadline is: {deadline |> calendar::to_string}");
}
```

---

## 3. Formatting and Parsing

### Custom Formatting
Use `calendar::format` with standard tokens (`%Y` for 4-digit year, `%m` for month, `%d` for day, `%H:%M:%S` for time):

```lateralus
fn main() {
    let now = calendar::now();
    let formatted = now |> calendar::format("%Y-%m-%d %H:%M:%S");
    
    io::println("Current timestamp: {formatted}");
}
```

### Parsing Strings into Dates
When dealing with untrusted user input or API payloads, use `try/recover` alongside `calendar::parse`:

```lateralus
fn parse_user_birthday(input: String) -> Result<CalendarDate, String> {
    try {
        input |> calendar::parse("%Y-%m-%d")
    } recover err {
        io::println("Failed to parse date: {err}")
        return Error("Invalid date format, expected YYYY-MM-DD")
    }
}
```

---

## 4. Calendar Views and Recurrence

### Generating Month Grids
You