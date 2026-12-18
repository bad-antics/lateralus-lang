# Finding gaps in one-minute sensor readings

This example ports a Python stream processor to the hosted C backend.
Each input row contains an unsigned Unix timestamp in seconds (1–12 ASCII
digits), a comma and a nonempty, unquoted reading. There is no header.
Use LF or CRLF. A final newline is optional. The reading is opaque and
cannot contain commas, quotes or line breaks.

The first row sets the phase of the one-minute sampling grid. Subsequent
timestamps must increase by whole multiples of 60 seconds. For each gap,
the output gives the first missing timestamp and how many readings are
missing. There is no assumption about the time before or after the input.
Invalid input exits with status 1. Earlier output may already have been
written, so check the exit status before using the results.

From the repository root with Python 3.10+, Lateralus and a C99 compiler:

```sh
lateralus c examples/sensor_gaps/sensor_gaps.ltl -o /tmp/gaps.c
cc -std=c99 -O2 /tmp/gaps.c -lm -o /tmp/gaps
printf '15,4.2\n195,4.6\n315,4.1\n' | /tmp/gaps
# 75,2
# 255,1
python examples/sensor_gaps/verify.py
```

The port uses the hosted runtime's C standard I/O functions to process
one byte at a time in constant space. The verification script uses the
checkout's CLI entry point. It checks fixed answers and invalid inputs,
then runs both programs on the same file spanning 250,000 sampling slots.
It checks the output on every run, discards one warmup per program, and
reports the median of seven alternating wall-clock runs including startup
and I/O. Compilation and data generation are outside the timed region.
