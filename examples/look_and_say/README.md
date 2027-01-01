# Look-and-say sequence

Original Python reference implementation and equivalent Lateralus port for issue #3105. Each term describes the runs of digits in the previous term: 1, 11, 21, 1211, 111221, ...

## Python

    python3 examples/look_and_say/look_and_say.py
    python3 examples/look_and_say/test_look_and_say.py

## Lateralus

    lateralus c examples/look_and_say/look_and_say.ltl -o look_and_say.c
    gcc -O2 -o look_and_say look_and_say.c && ./look_and_say

## Benchmark

Compare median wall-clock time generating the first 25 terms from 1, repeated runs, excluding compilation. No performance claim is made until both versions are measured on the same machine.

AI assistance was used to draft this implementation and its tests.
