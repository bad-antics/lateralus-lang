# Calendar arithmetic with Lateralus datetime

Use a calendar date when the question is “what day comes next?”, not “how many
seconds have elapsed?” For example, a report that closes one day after
February 28 should roll into March in 1900 but stay in February in 2000.
The Gregorian rules skip century years unless they are divisible by 400.
The [datetime module](../../stdlib/datetime.ltl) encodes that rule in
`is_leap_year`, which `days_in_month` uses for February.

## Run a clock-independent example

From the repository root, with the project installed as described in
[CONTRIBUTING.md](../../CONTRIBUTING.md), run:

```sh
lateralus run examples/datetime_calendar.ltl
```

Without installing it, run `PYTHONPATH="$PWD" python -m lateralus_lang run
examples/datetime_calendar.ltl` from a POSIX shell.

The [example](../../examples/datetime_calendar.ltl) uses the module's
calendar algorithm. It keeps the four calendar helpers in the example
because the Python CLI does not link `stdlib.datetime` imports in the
tested revision. It builds the same maps through assignment, avoiding the
parser's quoted-first-key map literal limitation. No compiler or stdlib
changes are needed to run the example. This checks the calendar algorithm,
not module import support.

## Read the fixed test vector

The first row is the number of days in February 1900 and 2000. Every later
row is `year month day`, in the order below:

| Input | Offset in days | Expected date |
| --- | ---: | --- |
| 1900-02-28 | +1 | 1900-03-01 |
| 2000-02-28 | +1 | 2000-02-29 |
| 2000-02-29 | +1 | 2000-03-01 |
| 1999-12-31 | +1 | 2000-01-01 |
| 2000-01-01 | -1 | 1999-12-31 |

```text
28 29
1900 3 1
2000 2 29
2000 3 1
2000 1 1
1999 12 31
```

`date` constructs a map for the supplied date at midnight. `add_days` adds
the offset to the day and walks across months until the day fits; a negative
offset walks backward using the previous month's length. For example, after
subtracting one day from January 1, the day counter is zero. Moving back to
December adds 31 and rolls the year back. The result is a new map, and the
original date is not modified.

The constructor rejects impossible dates. For example, changing the first
case to `date(1900, 2, 29)` makes the run fail with
`ValueError: day out of range for given month`.

Neither the input nor the expected output depends on the machine's clock,
locale, or time zone. This is date arithmetic, not a time-zone conversion.
