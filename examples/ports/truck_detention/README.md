# Truck detention in 15-minute blocks

This example uses an illustrative policy. Use absolute minutes from one
origin, including across midnight. Start the clock at the later of arrival
and appointment, allow 60 minutes, then count every started 15-minute block.
For an 08:00 appointment and 08:10 arrival, leaving at 09:25 costs one
block and leaving at 09:26 costs two. No currency or floating point is needed.

From the repository root on Linux with Python 3 and GCC installed, run

```sh
p=examples/ports/truck_detention
tmp=$(mktemp -d)
python3 -m lateralus_lang c "$p/port.ltl" -o "$tmp/port.c"
gcc -O3 "$tmp/port.c" -lm -o "$tmp/port"
python3 "$p/reference.py" > "$tmp/reference.txt"
"$tmp/port" > "$tmp/actual.txt"
diff -u "$tmp/reference.txt" "$tmp/actual.txt"
cat "$tmp/actual.txt"
```

Both programs check six boundary cases before the report. On failure
Python raises an exception and the compiled port prints the failing
case number instead of the report.

The three output lines count visits, visits with a charge, and total
billable blocks. They cover all arrival offsets from 60 minutes early
to 60 minutes late and all dwell times from 0 to 240 minutes inclusive.

```text
29161
19950
121230
```
