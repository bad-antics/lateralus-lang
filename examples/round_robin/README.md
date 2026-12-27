# Round-robin tournament fixture generator

Original Python reference implementation and equivalent Lateralus port of the
circle-rotation algorithm, for issue #3096. Every pair meets exactly once;
odd participant counts get one BYE per round.

## Python

    python3 examples/round_robin/round_robin.py
    python3 examples/round_robin/test_round_robin.py

Expected output for participants A, B, C, D: 3 rounds, 6 fixtures
(A vs D / B vs C, A vs C / D vs B, A vs B / C vs D).

## Lateralus

    lateralus c examples/round_robin/round_robin.ltl -o round_robin.c
    gcc -O2 -o round_robin round_robin.c && ./round_robin

## Benchmark

Compare median wall-clock time on identical inputs (for example 100
participants, repeated runs), excluding compilation. No performance claim
is made until both binaries are measured on the same machine.

AI assistance was used to draft this implementation and its tests; the
Python checks above were run before submission.
