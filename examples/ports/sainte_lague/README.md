# Sainte-Laguë seat allocation

With 60, 25 and 15 votes, seven seats go to A, B, A, C, A, A and B.
The final counts are 4, 2 and 1. Each round awards one seat to the party
with the largest `votes / (2 * seats_won + 1)`. The programs compare
cross products so an exact tie always goes to the earlier party. For
example, with votes (75, 25, 0), A wins the second seat on a 25 to 25 tie.

Both programs enumerate all 5,151 ordered splits of 100 votes, first for
7 seats and then for 120. A's votes increase from 0 to 100 and B's from
0 to 100 minus A's votes. C gets the rest. Each group of three output
lines gives the seats won by A, B and C. The largest possible cross
product in these runs is bounded by 100 * 239.

## Check and time the port

From the repository root with GCC and the development dependencies installed:

```sh
d=examples/ports/sainte_lague
python3 -m doctest "$d/sainte_lague.py"
python3 -m pytest -q tests/test_sainte_lague.py
python3 -m lateralus_lang c "$d/sainte_lague.ltl" -o seats.c
gcc -std=c99 -O2 seats.c -lm -o seats
python3 - <<'PY'
import sys
from benchmarks.run_benchmarks import measure

py = measure([sys.executable, "examples/ports/sainte_lague/sainte_lague.py"], warmup=2, iters=9)
native = measure(["./seats"], warmup=2, iters=9)
assert py["output"] == native["output"]
print("Median seconds (Python, native):", py["median"], native["median"])
print("Speedup:", py["median"] / native["median"])
PY
```

The test checks all 10,302 allocations using exact fractions. The lowest
winning quotient must rank ahead of the highest unused quotient, including
the tie rule. It then compares the native output with Python byte for byte.
Timing includes process startup and captured output, and excludes compilation.
