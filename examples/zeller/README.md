# Zeller congruence weekday calculator

Original Python reference implementation and equivalent Lateralus port for issue #3112. It computes the Gregorian weekday for a date and validates month lengths, including leap years.

## Python

    python3 examples/zeller/zeller.py
    python3 examples/zeller/test_zeller.py

Expected output: Sunday (2026-12-27).

## Lateralus

    lateralus c examples/zeller/zeller.ltl -o zeller.c
    gcc -O2 -o zeller zeller.c && ./zeller

The Lateralus version returns a weekday index: 0=Saturday, 1=Sunday, ..., 6=Friday.

## Benchmark

Compare median wall-clock time computing weekdays for every date in 1900-2100, repeated runs, excluding compilation. No performance claim is made until both versions are measured on the same machine.

AI assistance was used to draft this implementation and its tests.
