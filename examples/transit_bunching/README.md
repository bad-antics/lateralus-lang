# Transit bunching and passenger wait times (issue #2043)

A small transit analytics example ported from a Python reference to Lateralus.
It counts short gaps between bus arrivals, finds the longest run of bunched
buses, and estimates average passenger wait time.

## Status and scope

This directory is a reviewable draft prepared in response to
[issue #2043](https://github.com/bad-antics/lateralus-lang/issues/2043). The
issue asks maintainers to confirm several things before the port starts; those
items remain **unconfirmed** and are listed separately from what is actually
included here.

Awaiting maintainer confirmation (not confirmed by this change):

- Whether the recurring $25 port bounty applies, and whether this scope is
  reserved for the contributor.
- Whether contributions with disclosed Codex/AI assistance are eligible for
  the bounty.
- Whether Ko-fi via PayPal is available as a payment option.
- Whether the reconstructed reference matches the original Python source
  (the original was not included in the issue).

Included in this change (proposed for review, not an accepted bounty claim):

- `transit_bunching.py`: reconstructed Python reference, deterministic data
  generator, and CLI.
- `transit_bunching.ltl`: Lateralus port with the same metrics and output.
- `benchmark.py` plus `results.md` / `results.json`: repeated wall-clock
  comparison on one identical pre-generated arrival file, with compilation
  excluded from runtime samples.
- `tests/test_transit_bunching.py`: pytest coverage for boundary cases and
  self-consistency / published-baseline checks on both implementations.
- `README.md`: this document.

The 100,001-arrival dataset is **not checked in**. It is regenerated
deterministically on demand (generator command below; SHA-256 recorded in
`results.json` / `results.md`). `benchmark.py` generates it before timing and
removes it again if it did not exist beforehand.

## Disclosure

The issue states that Codex assisted with the Python reference and the
proposal. This port, its tests, documentation, and benchmark harness were also
prepared with AI/Codex assistance. Whether such assistance is eligible for the
bounty is a maintainer decision and is not assumed here.

## Metric definitions

Input is a series of arrival timestamps in seconds. Any input order is
accepted; duplicate timestamps represent simultaneous arrivals.

After sorting arrivals ascending and forming gaps
`gap[i] = arrivals[i] - arrivals[i - 1]`:

- **Short gap**: `gap * 2 < scheduled_interval`. The comparison is strict, so
  an exact half-headway (for example 300 s with a 600 s interval) is not
  short, while simultaneous arrivals (`gap == 0`) are short. Using integer
  multiplication avoids floating-point boundary issues.
- **`short_gaps`**: count of short gaps.
- **`longest_run`**: length of the longest consecutive run of short gaps.
  This is the "longest run of bunched buses" metric that reproduces the
  published value 7. (A run of `k` short gaps is reported as `k`, not `k + 1`
  buses.)
- **`mean_wait_ms`**: passenger wait estimate assuming passengers arrive
  uniformly, so gaps are length-biased:
  `int(sum(gap^2) / (2 * sum(gap)) * 1000)`, truncated via integer
  conversion. If the total span is 0 (fewer than two distinct timestamps) or
  there are fewer than two arrivals, the value is 0.

Canonical output line shared by both implementations:

```
short_gaps=<int> longest_run=<int> mean_wait_ms=<int>
```

## Reconstructed reference and baseline scope

The issue did not include the Python source. Therefore this repository cannot
prove fidelity to the original Python reference, and the checks here are
**self-consistency validation against a reconstruction plus reproduction of
the issue-published numbers**, not verification against the unavailable
original source. `transit_bunching.py` is reconstructed to reproduce the
published metrics using the definitions above; if maintainers provide the
original reference, run both on the same dataset and reconcile any difference
(especially the `longest_run` convention).

Dataset: 100,000 gaps generated with `random.Random(42)`; each gap is drawn
with `randint(0, 2 * scheduled_interval)` inclusive (0..1200 s for a 600 s
interval) and accumulated from arrival 0. Result: 100,001 arrivals, total span
60,025,825 s, 77 zero gaps, 80 gaps exactly equal to 300 s.

| Metric | Issue-published baseline |
|---|---|
| `short_gaps` | 25117 |
| `longest_run` | 7 |
| `mean_wait_ms` | 400535 |

`tests/test_transit_bunching.py` checks that the reconstructed reference and
the Lateralus port agree with each other and reproduce this published line on
the generated dataset.

## Files

| File | Purpose |
|---|---|
| `transit_bunching.py` | Reconstructed Python reference, generator, and CLI |
| `transit_bunching.ltl` | Lateralus port (`analyze`, `load_arrivals`, `main`) |
| `benchmark.py` | Generates input on demand, pre-transpiles Lateralus, times alternating runs |
| `data/arrivals_seed42.txt` | Generated on demand (not checked in; 100,001 lines) |
| `results.md` | Recorded method, baseline scope, correctness check, and timing table |
| `results.json` | Machine-readable timings, metadata, ordering, and dataset SHA-256 |
| `tests/test_transit_bunching.py` | Pytest suite (repo `tests/` directory) |

## Running

Run commands from the repository root:

```sh
# 1. Generate (or regenerate) the deterministic arrivals file
python3 examples/transit_bunching/transit_bunching.py \
  --generate examples/transit_bunching/data/arrivals_seed42.txt

# 2. Run the reconstructed Python reference on the generated data
python3 examples/transit_bunching/transit_bunching.py \
  --input examples/transit_bunching/data/arrivals_seed42.txt --interval 600

# 3. Run the Lateralus example (reads the fixed relative data path)
lateralus run examples/transit_bunching/transit_bunching.ltl

# 4. Run the tests
python3 -m pytest tests/test_transit_bunching.py -v

# 5. Run the repeated wall-clock comparison
python3 examples/transit_bunching/benchmark.py --iterations 5 --warmup 2
```

Both programs print `short_gaps=25117 longest_run=7 mean_wait_ms=400535` for
the generated dataset. Regenerating the data file after deleting it yields the
same SHA-256 recorded in `results.json`.

## Benchmark method and recorded results

Method (also recorded in `results.md` / `results.json`):

- `benchmark.py` generates `data/arrivals_seed42.txt` deterministically before
  timing (and removes it after the run if it was not already present). Both
  backends read that exact same file; its SHA-256 is recorded.
- The Lateralus source is transpiled once with
  `python3 -m lateralus_lang py` before warmup and timing. Transpile time is
  recorded separately and excluded from runtime samples.
- Each sample is the wall-clock time around one subprocess run
  (`time.perf_counter`), including process startup and data loading.
- **Lateralus execution path**: in toolchain 3.2.0, `lateralus run` transpiles
  the `.ltl` source to Python and executes the generated Python program in a
  subprocess (`lateralus_lang/compiler.py`: `Compiler.run_file` and
  `Compiler._run_python`). The timed Lateralus samples pre-transpile once and
  run that same generated program. These numbers therefore measure the
  **Python-transpiled execution path**, not an independent native/VM backend
  performance, and should not be read as one.
- 2 warmup runs and 5 measured runs per backend; every run's output is checked
  against the published line before recording.
- Backend order alternates each iteration (even runs: Python then Lateralus;
  odd runs: Lateralus then Python; warmup alternated similarly) to limit
  ordering/time-drift bias; the exact order is recorded in `results.md` and
  `results.json`.

Recorded on Python 3.11.6 (Linux x86_64) with 2 warmup + 5 measured runs:

| Backend | Median (s) | Min (s) | Mean (s) |
|---|---|---|---|
| Python reference (reconstructed) | 0.1622 | 0.1557 | 0.1673 |
| Lateralus port (Python-transpiled path, compile excluded) | 0.3787 | 0.3765 | 0.3869 |

Lateralus transpile time (`lateralus py`), excluded from runtime samples:
0.2275 s. Both backends produced the published baseline in every run. These
numbers describe only the recorded machine and runtime; no general speedup is
claimed.

## Test coverage

`tests/test_transit_bunching.py` covers, for the reconstructed Python
reference and the Lateralus port (the latter via
`python3 -m lateralus_lang run` with fixture data):

- simultaneous arrivals (`gap == 0`)
- exact half-headway (not short) and the 299/300/301 boundary
- unsorted input producing the same result as sorted input
- hand-checked wait-time and degenerate inputs (empty, single, zero span)
- the full 100,000-gap / seed 42 / 600 s published-baseline reproduction
- CLI generate/input round-trip and a benchmark harness smoke test (including
  transpiled-path metadata and alternating measurement order)

## Known limitations and upstream notes

- The C99 backend (`lateralus c`) in toolchain 3.2.0 cannot compile this
  source: it lacks lowering for `len`/`sorted`, typed list handling in the
  required form, and `io.read_file` in hosted mode. The port targets the
  Python-transpiled execution path used by `lateralus run`; no C backend
  support is faked.
- The `lateralus test` subcommand currently raises an existing
  `AttributeError` at `lateralus_lang/__main__.py:485` (`CompileResult` has
  `python_src`, not `code`). The compiler is left untouched; verification uses
  pytest plus `lateralus run`.
- `lateralus run` does not forward trailing script arguments, so the example
  reads a fixed data path relative to the repository root.

## Open questions for maintainers (not confirmed)

- Is the recurring $25 port bounty funded and available for this scope?
- Is a contribution with disclosed Codex/AI assistance eligible?
- Is Ko-fi via PayPal available as a payment option?
- Can maintainers provide the original Python reference to verify that the
  reconstructed definitions (input generation, `longest_run` convention,
  wait formula) match it?
- Is this directory/naming acceptable, and is separate work to support the
  example in `lateralus c` desired?
