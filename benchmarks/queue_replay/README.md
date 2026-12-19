# Finite-buffer queue replay: Python → native Lateralus

A small bursty-arrival queue simulator ported from Python to native Lateralus,
with an independent timestamped-FIFO checker, a pinned 1,000,000-tick trace,
and a reproducible median wall-time comparison.

## Claim and funding status

**Status: unconfirmed / not claimed.**

Issue [#1964](https://github.com/bad-antics/lateralus-lang/issues/1964) asks
whether the recurring **$25 Python port** slot is open and funded and says it
would “wait for confirmation before starting the port.” In this repository
snapshot (`e45f84e`):

- `BOUNTIES.md` lists a generic recurring `$25` port bounty whose conditions
  are: compile with `lateralus c` and beat the original on wall time.
- There is no maintainer confirmation for this issue, no recorded slot
  reservation or funding approval, and no `BOUNTIES-LOG.md` entry.

Accordingly, this work makes **no claim** that the bounty is reserved, funded,
approved, submitted, merged, or payable. The measured result below addresses
only the wall-time condition on this machine. Slot availability and funding
must still be confirmed with the maintainers.

## What is reconstructed and why

The issue text specifies the semantics, sample totals, 36-case cross-check, and
short Python example, but the original Python snippet and its 36 enumerated
cases are not present in the snapshot. The Python reference here is therefore a
reconstruction from the issue description, and the 36 cases are a disclosed
deterministic matrix (below). They are not claimed to be the original author's
verbatim files. The benchmark consequently compares native Lateralus against
this reconstructed Python reference, not the unavailable original baseline.

See [`../../DESIGN.md`](../../DESIGN.md) for the design record.

## Semantics

Each tick performs two steps in this fixed order:

1. **Admit arrivals first.** Up to `capacity` items fit; overflow is added to
   `dropped`.
2. **Serve second.** Remove up to `service` items from the front of the queue
   (`served += take`).
3. Every item still queued at the end of the tick contributes one item-tick:
   `waiting += qlen_after_service`.

Arrivals served in their arrival tick wait 0 ticks. Dropped items never wait.
Items still queued at the end of the run have already been counted for each
tick they remained; the final queue size is reported as `residual`.

Servicing before admission is a different simulator and is not treated as an
equivalent implementation.

### Fixed sample

`batches = [4, 5, 0, 1]`, `capacity = 5`, `service = 2`:

| Tick | Arrivals | Admitted | Dropped Δ | qlen before service | Served | qlen after = waiting Δ |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 4 | 4 | 0 | 4 | 2 | 2 |
| 1 | 5 | 3 | 2 | 5 | 2 | 3 |
| 2 | 0 | 0 | 0 | 3 | 2 | 1 |
| 3 | 1 | 1 | 0 | 2 | 2 | 0 |

Totals: **served = 8, dropped = 2, waiting = 6, residual = 0**.

Edge behavior:

- `capacity = 0`: every arrival is dropped; served, waiting and residual are 0.
- `service = 0`: nothing is served; waiting accumulates queued items at every
  tick end, including items still queued at the end of the run.

## Implementations

- [`python/queue_replay.py`](python/queue_replay.py)
  - `simulate()` keeps only a scalar queue length.
  - `timestamp_fifo()` is the independent check: it stores each admitted
    item's arrival tick in a `deque`, settles `tick - arrival_tick` on service,
    and settles remaining items at the final tick. It does not call or share
    the aggregate loop.
  - `run_trace()` consumes one raw byte per tick, updating queue totals and the
    rolling input hash in one pass.
- [`lateralus/queue_replay.ltl`](lateralus/queue_replay.ltl)
  - Native Lateralus source, built with `lateralus c` and `gcc -O2 -std=c99`.
  - `simulate()` is the aggregate simulator; `fifo_check()` uses a 64-slot
    ring of per-item arrival ticks for the independent check and explicitly
    rejects capacities above 64 rather than overwriting timestamps.
  - The only foreign call is `extern fn getchar() -> i32` for raw stdin bytes.
    Queue admission, service, FIFO timestamps, waiting and hashing are all
    Lateralus code; no Python runtime is involved in the native binary.
  - The native entry point runs the sample and 36 cases, then reads stdin:
    0 bytes skips the trace; exactly 1,000,000 bytes runs it; any other size is
    an error with non-zero exit. `lateralus run` is not a target because the
    interpreter does not bind `getchar`; the native C build is the target.

Both implementations emit the same deterministic key-value lines; the harness
requires byte-for-byte equality before timing.

## 36 independent-check cases

The case matrix is `CAPACITIES × SERVICES` with both sets equal to
`[0, 1, 2, 3, 5, 8]`, using the fixed 8-tick batch list
`[4, 5, 0, 1, 0, 3, 7, 2]`.

- Ordering: capacity outer, service inner, indices 1..36.
- Zero capacity: 6 cases. Zero service: 6 cases. Both zero: case 1.
- For every case, the aggregate simulator and timestamped FIFO must agree on
  `(served, dropped, waiting)`; `summary cases=36 matched=36` is required.

The sample is run separately and is not one of the 36.

## Pinned million-tick input

- File: [`trace/trace_1m.bin`](trace/trace_1m.bin) — exactly 1,000,000 raw
  bytes, one unsigned byte per tick, values `0..55`.
- SHA-256: `0c620d77a136dc7caa475e4ee5f07d21951417e1690b150a19062baae06a2d01`
  (also in [`trace/trace_1m.sha256`](trace/trace_1m.sha256)).
- Generator: [`trace/generate_trace.py`](trace/generate_trace.py), fixed
  xorshift32 state `0x1964C0DE`:

  ```text
  state ^= (state << 13) & 0xFFFFFFFF
  state ^= state >> 17
  state ^= (state << 5) & 0xFFFFFFFF
  state &= 0xFFFFFFFF
  arrivals = (state >> 27) & 0x1F
  if t % 125 == 124: arrivals += 24
  ```

  No clock, OS entropy, random module, or seed argument is used.
- Python reads the file by path. Native reads the **same file** from stdin via
  shell redirection / file-descriptor redirection.
- Trace parameters: `capacity = 5`, `service = 2`.
- Rolling byte hash (`h = (h * 131 + byte) mod 2147483647`): `642610787`.
- Pinned trace totals: `served=1998725`, `dropped=13697885`,
  `waiting=2897891`, `residual=3`.

## Build and reproduce

Run from the repository root. The harness uses the same toolchain as the local
snapshot and writes generated artifacts under `benchmarks/queue_replay/build/`
(ignored by git).

```bash
# 1. Verify the pinned trace against its generator and checksum
python3 benchmarks/queue_replay/trace/generate_trace.py --check

# 2. Correctness gate: transpile, gcc build, 36 cases + sample + trace parity
python3 benchmarks/queue_replay/run_compare.py --check-only

# 3. Full correctness + 3 warmups + 15 measured runs per backend
python3 benchmarks/queue_replay/run_compare.py --runs 15 --warmup 3
```

Equivalent manual build/run:

```bash
python -m lateralus_lang c benchmarks/queue_replay/lateralus/queue_replay.ltl \
  -o benchmarks/queue_replay/build/queue_replay.c
gcc -O2 -std=c99 -o benchmarks/queue_replay/build/queue_replay_c \
  benchmarks/queue_replay/build/queue_replay.c -lm

# Python on the trace
python3 benchmarks/queue_replay/python/queue_replay.py \
  --trace benchmarks/queue_replay/trace/trace_1m.bin

# Native on the same trace through stdin
benchmarks/queue_replay/build/queue_replay_c \
  < benchmarks/queue_replay/trace/trace_1m.bin
```

With no trace, Python (no `--trace`) and native (`< /dev/null`) both run the
sample and 36 cases and print `trace bytes=0 skipped=1`.

## Measurement method

- Both backends execute the same complete workload: fixed sample + 36 cases +
  the same 1,000,000-tick trace.
- Timing is whole-process wall time: `time.perf_counter()` wraps
  `subprocess.run`. Process startup, trace I/O, and the 38 fixed output records
  are included. Output is redirected to `/dev/null` during timing; identical
  output was verified before timing.
- 3 warmup runs per backend, then 15 measured runs per backend. Order alternates
  each measured round (`python,native`, then `native,python`, …).
- No samples are discarded. Medians, min/max/mean, MAD and speedup are computed
  from all raw samples.
- Transpilation and gcc compile time are measured separately and excluded from
  runtime samples. The trace SHA-256, rolling input hash, raw samples,
  environment, commands and build durations are recorded in
  [`results/performance.json`](results/performance.json).

## Measured result (recorded run)

The recorded run is dated `2026-12-19T19:05:33+00:00` on Linux x86_64,
Intel Xeon Platinum (4 logical CPUs), CPython 3.11.6, gcc 12.3.0, and
lateralus-lang 3.2.0. Full raw samples and environment are in
[`results/performance.md`](results/performance.md) and
[`results/performance.json`](results/performance.json).

| Backend | Runs | Median wall time (s) | Min (s) | Max (s) |
|---|---:|---:|---:|---:|
| Python 3.11.6 | 15 | 0.422071024 | 0.411871752 | 0.441884351 |
| Native (`lateralus c` + gcc -O2) | 15 | 0.006812460 | 0.006597017 | 0.007704415 |

- Measured Python/native median ratio: **61.956×** (Python median ÷ native
  median from the recorded raw samples).
- Build time excluded from those samples: 0.576601 s (transpile + gcc).
- On this run the native binary was faster than the **reconstructed Python
  reference** (61.956× median). Because the original Python snippet was not
  available, this does not establish that the recurring port bounty's
  “beat the original on wall time” rule is met. Slot availability, funding,
  review, or payment remain **unconfirmed**.
- Re-running the benchmark may produce different numbers due to machine load;
  the recorded JSON is the source for the figures above. The report generator
  states honestly when native is not faster instead of assuming a speedup.

## Verification artifacts

- [`results/output.txt`](results/output.txt): canonical output from the
  correctness run; Python and native outputs were byte-identical (4,391 bytes).
- [`results/cases.json`](results/cases.json): sample, all 36 case results,
  parity flags, trace stats and input fingerprint.
- [`results/performance.json`](results/performance.json) and
  [`results/performance.md`](results/performance.md): raw samples, medians,
  build timing, environment, commands and measured conclusion.
- [`../../tests/test_queue_replay.py`](../../tests/test_queue_replay.py): pytest
  coverage for sample semantics, operation order, edge cases, 36-case parity,
  trace determinism, and honest benchmark-report branches.
