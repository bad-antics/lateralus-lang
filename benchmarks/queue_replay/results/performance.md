# Queue Replay Performance Results

Generated (UTC): `2026-12-19T19:05:33+00:00`

Claim / funding status: **unconfirmed** — see README; no funding or slot confirmation is claimed.

## Measured result

Measured median wall time: Python 0.422071 s, native 0.006812 s; Python/native median ratio 61.96x (native faster than the reconstructed Python reference on this measurement).

- Speedup ratio vs reconstructed Python reference (median Python / median native): **61.956x**
- Native faster than the reconstructed Python reference in this run: **true**
- Baseline scope: the Python reference is reconstructed from the issue text because the original snippet was unavailable; this is not a claim about the original baseline or bounty eligibility.

| Backend | Runs | Median (s) | Min (s) | Max (s) | Mean (s) | MAD (s) |
|---|---:|---:|---:|---:|---:|---:|
| Python 3.11.6 | 15 | 0.422071024 | 0.411871752 | 0.441884351 | 0.424704210 | 0.005973737 |
| Native (`lateralus c` + gcc -O2) | 15 | 0.006812460 | 0.006597017 | 0.007704415 | 0.006849987 | 0.000116233 |

## Method

- Warmup runs per backend: 3; measured runs per backend: 15; Python/native order alternates each measured round.
- Each sample is whole-process wall time via `time.perf_counter()` around `subprocess.run`; process startup, trace I/O, 38 fixed records, and the 1,000,000-tick loop are included.
- stdout/stderr are redirected to `/dev/null` during timing; byte-identical full output was verified beforehand.
- No sample is discarded. Median, min, max, mean and MAD are computed from all measured samples.
- Transpilation and gcc build time are excluded from runtime samples and recorded separately (0.576601 s total for this run).
- Same workload for both backends: fixed sample + 36 checker cases + the exact same pinned trace file (Python reads by path, native reads the file as stdin).

## Workload and trace

- Trace: `benchmarks/queue_replay/trace/trace_1m.bin`
- Bytes: 1000000 (one raw byte per tick; values 0..55)
- SHA-256: `0c620d77a136dc7caa475e4ee5f07d21951417e1690b150a19062baae06a2d01`
- Rolling input hash (`h = (h*131 + byte) mod 2147483647`): 642610787
- Trace parameters: capacity 5, service 2
- Trace totals: served=1998725, dropped=13697885, waiting=2897891, residual=3

## Commands

```bash
python3 benchmarks/queue_replay/run_compare.py --runs 15 --warmup 3
/usr/bin/python3 benchmarks/queue_replay/python/queue_replay.py --trace benchmarks/queue_replay/trace/trace_1m.bin
# native (stdin redirected to the pinned trace):
benchmarks/queue_replay/build/queue_replay_c < benchmarks/queue_replay/trace/trace_1m.bin
```

Build commands:

```bash
/usr/bin/python3 -m lateralus_lang c benchmarks/queue_replay/lateralus/queue_replay.ltl -o benchmarks/queue_replay/build/queue_replay.c
gcc -O2 -std=c99 -o benchmarks/queue_replay/build/queue_replay_c benchmarks/queue_replay/build/queue_replay.c -lm
```

## Environment

- Platform: `Linux-6.6.102-5.3.1.alnx4.x86_64-x86_64-with-glibc2.38`
- CPU: `Intel(R) Xeon(R) Platinum` (4 logical CPUs)
- Python: `CPython 3.11.6` (`/usr/bin/python3`)
- gcc: `gcc (GCC) 12.3.0 20230508 (Anolis OS 12.3.0-15)`
- Lateralus: `lateralus-lang 3.2.0`
- Git revision: `e45f84eba5b581d289ad883febdac0e84724ebed` (worktree dirty/uncommitted at measurement: `True`)

## Raw samples

| Round | Order | Python (s) | Native (s) |
|---:|---|---:|---:|
| 1 | python,native | 0.428082229 | 0.006845554 |
| 2 | native,python | 0.422071024 | 0.006991196 |
| 3 | python,native | 0.418905047 | 0.006676696 |
| 4 | native,python | 0.420263878 | 0.006681971 |
| 5 | python,native | 0.420831091 | 0.006776543 |
| 6 | native,python | 0.414565915 | 0.006696227 |
| 7 | python,native | 0.419588920 | 0.006887322 |
| 8 | native,python | 0.422288308 | 0.007029976 |
| 9 | python,native | 0.440737894 | 0.006863310 |
| 10 | native,python | 0.441884351 | 0.007704415 |
| 11 | python,native | 0.432575783 | 0.006597017 |
| 12 | native,python | 0.428044761 | 0.006605748 |
| 13 | python,native | 0.420350448 | 0.006812460 |
| 14 | native,python | 0.428501742 | 0.006765256 |
| 15 | python,native | 0.411871752 | 0.006816107 |

## Interpretation limits

- These numbers describe only this machine, snapshot and run; they are not a claim about other hardware, other Python versions, or the repository's unrelated benchmarks.
- The conclusion and speedup are computed from the raw samples in `performance.json`; if the ratio were <= 1 the report would state that native was not faster.
- This compares native against the reconstructed Python reference, not the unavailable original snippet; slot availability, funding, review and payment remain unconfirmed.
