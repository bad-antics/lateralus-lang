# Brent's Cycle Detection (Python -> Lateralus Port)

Idiomatic port of **Brent's cycle detection algorithm** (Richard Brent, 1980)
from Python to Lateralus, compiled to native code via `lateralus c` and
benchmarked against CPython.

## What It Computes

For each modular quadratic map `x_{n+1} = (x_n^2 + c) mod m` starting at `x_0`,
computes:

- `lam`: the cycle length (period)
- `mu`: the index where the cycle begins (tail length)

The workload sweeps 4,000 distinct `(m, c, x_0)` triples with moduli in
`[1_000_003, 1_387_906]`, keeping all intermediates inside signed 64-bit integer
range so the C99 backend matches CPython bit-for-bit.

## Files

- `brent_cycle.py` - Python reference implementation (~50 lines of logic)
- `brent_cycle.ltl` - Lateralus port (compiles cleanly with `lateralus c`)
- `bench.py` - Reproducible parity check and wall-time benchmark

## How to Run

```bash
# Type-check the Lateralus port
lateralus check examples/ports/brent_cycle/brent_cycle.ltl

# Run the parity check + wall-time benchmark (9 runs after 2 warmups)
python3 examples/ports/brent_cycle/bench.py
```

## Benchmark Results

Measured on **Darwin arm64**, **Python 3.15.3**, **Apple clang 21.0.0**
(`gcc -O2 -std=c99`):

```text
Output (byte-identical): ['1155214', '572153', '594795852']
Runs: 9 (after 2 warmups)
Python reference : median  508.11 ms (min 500.44, max 599.69)
Lateralus -> C99 : median   26.99 ms (min 26.00, max 28.23)
Speedup          : 18.83x faster
```

## Manual Verification

```bash
# Python reference
python3 examples/ports/brent_cycle/brent_cycle.py
# 1155214
# 572153
# 594795852

# Lateralus -> C99
lateralus c examples/ports/brent_cycle/brent_cycle.ltl -o /tmp/brent_cycle.c
gcc -O2 -std=c99 /tmp/brent_cycle.c -o /tmp/brent_cycle
/tmp/brent_cycle
# 1155214
# 572153
# 594795852
```
