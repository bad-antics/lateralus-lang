# Josephus problem

Original Python reference implementation and equivalent Lateralus port for issue #3102. People are numbered from 1 and every k-th person is eliminated; the Python version returns the full elimination order and also computes the survivor with the standard recurrence.

## Python

    python3 examples/josephus/josephus.py
    python3 examples/josephus/test_josephus.py

Expected output for n=7, k=3: elimination order [3, 6, 2, 7, 5, 1, 4], survivor 4.

## Lateralus

    lateralus c examples/josephus/josephus.ltl -o josephus.c
    gcc -O2 -o josephus josephus.c && ./josephus

## Benchmark

Compare median wall-clock time on identical inputs (for example survivor(100000, 3), repeated runs), excluding compilation. No performance claim is made until both versions are measured on the same machine.

AI assistance was used to draft this implementation and its tests.
