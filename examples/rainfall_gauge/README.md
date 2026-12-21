# Rainfall Gauge Resets and Storm Totals

Candidate Python reference and Lateralus port for
[issue #2195](https://github.com/bad-antics/lateralus-lang/issues/2195).

- `rainfall_gauge.py` - ~50-line Python reference implementation and CLI.
- `rainfall_gauge.ltl` - Lateralus port, runnable by the interpreter and
  compilable through `lateralus c` + `gcc -O2 -std=c99`.
- `benchmark.py` - builds the compiled port outside the timer, compares
  outputs, measures median end-to-end wall time over repeated runs, and writes
  the verdict and raw results under `results/`.
- `results/benchmark.json`, `results/benchmark.md` - recorded run with raw
  samples, environment, compile durations (separate from run timings), and
  verdict.
- `results/output_python.txt`, `results/output_lateralus_c.txt` - saved
  canonical outputs (byte-identical).
- `STATUS.md` - eligibility, slot, and payout status with sources.

## Input and aggregation semantics

Readings are a deterministic sequence of non-negative integers in **tenths of a
millimeter (0.1 mm)**. No floating point is used anywhere.

- Initial baseline is 0, so the first non-zero reading contributes its full
  accumulated amount.
- If `reading >= previous`, the increment `reading - previous` is added.
  Equal consecutive readings are dry intervals and add 0.
- If `reading < previous`, a gauge reset is detected: `resets` increments,
  the current storm segment is closed, and a new segment starts with the
  reading as its initial accumulation. Partial drops are treated the same as
  a reset to a lower cumulative value.
- Total rainfall is the sum of all segment totals.

Example: `[0, 3, 5, 0, 2]` has increments 0, 3, 2, then a reset (new segment
starts at 0), then 2 -> storm totals `[5, 2]`, total `7 tenths`, `resets=1`.
The naive delta-only interpretation that drops pre-reset accumulation (yielding
2) is not used.

Negative readings are rejected: `aggregate()` raises `ValueError` and the CLI
exits with status 2 and an error on stderr.

## Output contract

Both implementations print the same line-oriented `key=value` report:

```
units=tenths_of_a_millimeter
storm_0_tenths_mm=5
storm_1_tenths_mm=2
total_tenths_mm=7
resets=1
```

`storm_<i>_tenths_mm` entries are in input order and number `resets + 1`.
`total_tenths_mm` is the overall total and `resets` is the reset count.

## Running

Python reference (default canonical deterministic input `[0, 3, 5, 0, 2]`;
optional positional integers override the input for testing):

```sh
python examples/rainfall_gauge/rainfall_gauge.py
python examples/rainfall_gauge/rainfall_gauge.py 4 4 7 7 2 2 5 0 0 3
```

Lateralus port via interpreter:

```sh
python -m lateralus_lang run examples/rainfall_gauge/rainfall_gauge.ltl
```

Compile the Lateralus port to a native binary (compilation outside timing):

```sh
python -m lateralus_lang c examples/rainfall_gauge/rainfall_gauge.ltl -o /tmp/rainfall_gauge.c
gcc -O2 -std=c99 -o /tmp/rainfall_gauge_c /tmp/rainfall_gauge.c -lm
/tmp/rainfall_gauge_c
```

C99 backend compatibility notes (verified in this repository snapshot): the
port keeps aggregation in `main()` (list-typed function parameters emit invalid
C), carries an explicit length `n` (bare `len()` is not lowered), uses
`(x as str)` casts instead of `str()` inside concatenation, and prints one
line per `println` (escaped newlines in string literals are not emitted
correctly by the C backend).

## Benchmark

```sh
python examples/rainfall_gauge/benchmark.py
# optional: --iters 21 --warmup 3 --output-dir <dir>
```

Methodology:

- The Lateralus port is transpiled with `lateralus c` and compiled with
  `gcc -O2 -std=c99` before any timing; compile durations are recorded
  separately and excluded from run samples.
- Both implementations run the same deterministic input, and their stdout is
  verified byte-identical before and after timing.
- 3 warmup runs per implementation are discarded; 21 measured runs per
  implementation are taken in alternating order.
- Each sample is `time.perf_counter()` around `subprocess.run(...)`: end-to-end
  wall time including process startup.

Recorded result (`results/benchmark.json` / `results/benchmark.md`):

| Implementation | Runs | Median (s) | Min (s) | Max (s) |
|---|---:|---:|---:|---:|
| Python reference | 21 | 0.052250 | 0.047616 | 0.055009 |
| Compiled Lateralus | 21 | 0.001368 | 0.001231 | 0.002362 |

Environment: Linux x86_64 (kernel 6.6.102), 4 CPUs, Python 3.11.6, gcc 12.3.0,
lateralus-lang 3.2.0. Separate compile duration for that run: 0.419 s
(transpile 0.230 s + gcc 0.189 s) and it is not part of any run sample.

Verdict recorded by the harness: compiled Lateralus median 0.001368 s vs
Python median 0.052250 s -> compiled port wins (~38.2x median speedup), so the
issue's performance condition for submission is **met** for this run. The
measurement is small-workload end-to-end time dominated by process startup;
values are reported as measured and are machine-dependent. Output mismatch
before or after timing causes the harness to exit non-zero without writing
results.

This technical verdict does not establish bounty eligibility. See `STATUS.md`:
the task remains unassigned and no submission/claim is made.

## Tests

```sh
pytest tests/test_rainfall_gauge.py -v
```

Coverage: reference sample `[0, 3, 5, 0, 2]` -> total 7 / resets 1, dry
intervals, first non-zero reading, multiple and partial resets, interpreter vs
compiled-C output equality (including deterministic edge vectors), benchmark
contract fields/median/verdict logic, and honest verdict behavior in both
directions.
