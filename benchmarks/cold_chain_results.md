# Cold-chain temperature excursion summary — Python → Lateralus port

Bounty issue: <https://github.com/bad-antics/lateralus-lang/issues/3093>

## What it computes

`summarize_excursions(readings, low, high, step=1)` groups timestamped
temperature readings that fall outside the **inclusive** safe range
`[low, high]`.

Each returned interval is:

`[start_ts, last_ts, sampled_minutes, peak_excursion, ongoing]`

- `start_ts` / `last_ts`: timestamps of the first and last out-of-range reading
  in the interval.
- `sampled_minutes = last_ts - start_ts + step`.
- `peak_excursion`: largest distance from the nearest limit
  (`high - temp` for hot, `temp - low` for cold).
- An in-range reading ends the current interval. A missing reading (timestamp
  jump not equal to `step`) also ends it. An interval still active at the end of
  the log has `ongoing = 1`.
- Example: range `2..8`, readings `4, 9, 10, 8 °C` one minute apart →
  `[[1, 2, 2, 2, 0]]`: one closed two-minute interval peaking at 2 °C above the
  limit.

## Files

- `benchmarks/reference/cold_chain.py` — Python reference implementation,
  deterministic benchmark fixture and shared digest helper.
- `examples/generated/cold_chain.ltl` — Lateralus streaming port with pinned
  `@test` vectors and the 1,000,000-reading benchmark entry point.
- `tests/test_cold_chain.py` — Python `unittest` coverage: issue example,
  inclusive bounds, both breach sides, gaps, unfinished intervals, custom step,
  single open breach, digest parity, benchmark fixture shape.
- `benchmarks/bench_cold_chain.py` — subprocess comparison harness; checks the
  outputs match before timing.

## Lateralus C backend note

The current `lateralus c` backend does not lower nested lists or list-element
arithmetic correctly for this pattern (it emits `ltl_value_t` where a C list
pointer or integer is required, and its `assert_eq` builtin is unavailable to
the C path). The Lateralus port therefore streams one reading at a time
through the same state machine instead of materialising the output list, and
folds every closed interval into an order-sensitive digest:

```
h = 0
for field in [start_ts, last_ts, sampled_minutes, peak_excursion, ongoing]:
    h = (h * 131 + field) % 1000000007
```

The Python reference computes the same digest from its full interval list.
The benchmark prints this digest and both implementations must print
`254874166`. This keeps the port buildable with the **unmodified** stock C
backend while preserving the exact grouping/peak/ongoing semantics.

## Build and run

```sh
python -m lateralus_lang c examples/generated/cold_chain.ltl -o examples/generated/cold_chain.c
# use any C99 compiler; the measurements below used zig 0.13.0 cc
zig cc -O2 -std=c99 -w -o examples/generated/cold_chain.exe examples/generated/cold_chain.c -lm
./examples/generated/cold_chain.exe
# -> 254874166
python benchmarks/reference/cold_chain.py
# -> 254874166
python benchmarks/bench_cold_chain.py examples/generated/cold_chain.exe
```

On Linux/macOS replace the zig invocation with e.g.
`gcc -O2 -std=c99 -o examples/generated/cold_chain examples/generated/cold_chain.c -lm`.

## Verification

- Python reference: `python tests/test_cold_chain.py` → **10/10 tests OK**.
- Lateralus `@test` vectors in `examples/generated/cold_chain.ltl`: **8/8 pass**
  through the compiler's Python backend (`Compiler.run_source`). The
  `lateralus test` CLI command in this checkout currently hits an unrelated
  `AttributeError: 'CompileResult' object has no attribute 'code'`.
- Compiled Lateralus output matches the Python reference digest.

## Benchmark

Environment: Windows, Python 3.12.14, Lateralus toolchain 3.2.0,
`zig cc 0.13.0` with `-O2 -std=c99 -w`. Both programs build the identical
deterministic 1,000,000-reading fixture in memory, run the complete summary
and print the checksum; compilation is excluded and each figure is the median
of 7 timed subprocess runs after one warm-up.

| Implementation | Median wall time | Timed runs (ms) |
|---|---:|---|
| Python 3.12.14 reference | 385.7 ms | 373.3, 367.4, 394.1, 363.3, 385.7, 437.9, 495.8 |
| Lateralus 3.2.0 → C99 (`-O2`) | 11.6 ms | 14.0, 12.9, 11.2, 11.6, 12.2, 10.2, 10.7 |

**Speedup: 33.25×** (Lateralus compiled binary is faster than Python).

Output digest for both: `254874166`. Reference summary for the same fixture:
1,838 intervals, 462,848 sampled minutes, peak excursion 3, start-timestamp sum
936,142,480, 0 ongoing intervals.
