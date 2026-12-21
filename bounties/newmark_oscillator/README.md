# Newmark Oscillator — Issue #1966 Bounty Delivery

Original Python reference implementation and Lateralus C99 port of a
Newmark-beta (average acceleration) solver for a damped oscillator under a
time-varying load, prepared for `bad-antics/lateralus-lang` issue #1966.

**Confirmation status:** issue availability, eligibility of the new Python
reference, and the $25 bounty funding are all **pending confirmation** (not
confirmed). See [`STATUS.md`](STATUS.md). This directory is a pre-confirmation
draft and makes no claim of approval or funding.

## Files

| Path | Purpose |
|---|---|
| `newmark.py` | Original ~50-line Python reference program |
| `newmark.ltl` | Lateralus port using the same Newmark algorithm |
| `build.py` | Transpiles `newmark.ltl` with `lateralus_lang c` and compiles the C99 output |
| `verify.py` | Checks byte-identical outputs, free-response errors vs analytical solution, optional interpreter check |
| `bench.py` | Repeated same-machine wall-time benchmark with environment metadata and reports |
| `STATUS.md` | Bounty confirmation checklist (all items pending confirmation) |
| `.gitignore` | Ignores `build/`, `__pycache__/`, `*.pyc` |
| `results/verification.txt` | Logged verification report |
| `results/timing.json` | Benchmark metadata, raw samples, and summary statistics |
| `results/timing.md` | Human-readable benchmark report |

The design notes live at [`../../DESIGN.md`](../../DESIGN.md).

## Quick start

Run from this directory (`bounties/newmark_oscillator`):

```bash
# 1. Transpile and compile the Lateralus port
python3 build.py

# 2. Run the full verification (add --check-run for the interpreter check)
python3 verify.py --check-run

# 3. Reproduce the timing benchmark and regenerate results/timing.{json,md}
python3 bench.py --warmup 2 --runs 11

# 4. Compare both programs directly (both print 9 numbers, no arguments)
python3 newmark.py
./build/newmark_c
```

Prerequisites: Python 3 with the repository's `lateralus_lang` package, and a
C99 compiler (default `gcc`, else `cc`; override with `--cc` or `$CC`).
`build.py`, `verify.py`, and `bench.py` invoke the compiler through
`python3 -m lateralus_lang` from the repository root with the repository root
first on `PYTHONPATH`, so they always use this checkout's toolchain.

### Raw build commands

`build.py` runs these two commands (from the repository root; equivalent to
using a `lateralus` launcher that points at this repository):

```bash
python3 -m lateralus_lang c \
  bounties/newmark_oscillator/newmark.ltl \
  -o bounties/newmark_oscillator/build/newmark.c

gcc -O2 -std=c99 -ffp-contract=off \
  -o bounties/newmark_oscillator/build/newmark_c \
  bounties/newmark_oscillator/build/newmark.c -lm
```

If a `lateralus` command from this same repository is on `PATH`, the first
command is equivalent to `lateralus c newmark.ltl -o build/newmark.c`.
Do not use a `lateralus` launcher installed from a different checkout
(inspect the package path from the repository root with
`python3 -c "import lateralus_lang; print(lateralus_lang.__file__)"`).
Flags: `-O2` for optimization, `-std=c99` for a fixed C language mode,
`-ffp-contract=off` to prevent FMA contraction from changing floating-point
operation order, and `-lm` for `sin`. No fast-math flags are used.
`build.py --reuse` only reuses an existing binary when `build/newmark.c` is at
least as new as `newmark.ltl` and `build/newmark_c` is at least as new as
`build/newmark.c`; otherwise it rebuilds.

## Model and shared contract

The programs integrate the damped oscillator

```text
m u'' + c u' + k u = p(t),   p(t) = AMP * sin(OMEGA * t)
```

with the Newmark average-acceleration method (`beta = 1/4`, `gamma = 1/2`),
using identical shared parameters, initial conditions, time step, fixed load
history, and output convention in both implementations:

| Item | Value |
|---|---|
| `M`, `C`, `K` | `1.0`, `0.4`, `4.0` |
| `DT` | `0.001` |
| Forced run: `U0`, `V0`, `AMP`, `OMEGA`, `STEPS` | `0.0`, `0.0`, `1.0`, `3.0`, `500000` |
| Free-response checks: `FREE_TIMES` | `0.25`, `0.5`, `1.0` seconds |
| Free-response scenario | `u0 = 1.0`, `v0 = 0.0`, `amp = 0.0`, `omega = 0.0`, with `steps = 250`, `500`, `1000` |

With `c1 = 4/DT^2`, `c2 = 4/DT`, `c3 = 2/DT`, `k_hat = K + C*c3 + M*c1`, and
`half = 0.5*DT`, both programs start from `u = u0`, `v = v0`,
`a = (0.0 - C*v0 - K*u0)/M`, `digest = 0.0`, and for `n = 1..steps` compute:

```text
t     = float(n) * DT
p     = amp * sin(omega * t)
u_new = (p + M*(c1*u + c2*v + a) + C*(c3*u + v)) / k_hat
a_new = c1*(u_new - u) - c2*v - a
v_new = v + half*(a + a_new)
digest += u*u + v*v
```

The Python reference (`newmark.py`, 52 lines) and the Lateralus port
(`newmark.ltl`) implement these same expressions in the same order.
`newmark.ltl` prints each displacement/velocity with the C backend's
`printf("%.17g\n")`; `newmark.py` uses `format(x, ".17g")` to match that
output byte-for-byte.

### Output contract

Both programs take no arguments and print exactly 9 lines to stdout: for each
of the 3 free-response checkpoints, `u` then `v` (6 lines), followed by the
forced-run final `u`, final `v`, and trajectory digest (3 lines). The reference
output (sha256
`23034e198f83e5411db58588aaad7d1078f921902e00de1fa84eafdcba03afe5`) is:

```text
0.88154650507995269
-0.91247370955782692
0.56897217295867863
-1.525515192221548
-0.25806981681826396
-1.5032317274271345
0.19295831007073805
-0.072769504037262817
95006.494770589488
```

## Verification

```bash
python3 verify.py                 # uses default tolerances 1e-4 / 1e-4
python3 verify.py --check-run     # also checks `python3 -m lateralus_lang run newmark.ltl`
python3 verify.py --rebuild       # force a fresh transpile + compile
```

`verify.py` checks:

1. **Cross-implementation output**: Python reference stdout and compiled
   Lateralus C binary stdout are captured in binary mode and compared as raw
   bytes (byte-identical); maximum numeric difference across all 9 values is
   `0`.
2. **Free response vs analytical solution**: for the underdamped oscillator
   with `alpha = C/(2M)`, `wd = sqrt(K/M - alpha^2)`,
   `B = (v0 + alpha*u0)/wd`, the analytical solution
   `u(t) = exp(-alpha*t)*(u0*cos(wd*t) + B*sin(wd*t))` and
   `v(t) = exp(-alpha*t)*(v0*cos(wd*t) - (u0*wd + alpha*B)*sin(wd*t))`
   is compared against the 6 free-response outputs of both implementations at
   all three checkpoints. Per-point absolute and relative errors are printed
   in [`results/verification.txt`](results/verification.txt).
3. **Forced response vs analytical solution**: at `t = STEPS*DT = 500`, the
   forced final `u` and `v` of both implementations (output lines 7 and 8) are
   compared against the closed-form solution of
   `m u'' + c u' + k u = AMP sin(OMEGA t)` with zero initial conditions
   (particular solution plus damped homogeneous term). This independently
   checks the load discretization `p(t_n) = AMP*sin(OMEGA*t_n)` and forced
   response, not just Python/C agreement.
4. **Optional interpreter check** (`--check-run`): `lateralus run` output is
   compared numerically against the Python reference within `1e-12`.

Recorded result (`results/verification.txt`, `RESULT: PASS`):

- Python stdout == C stdout byte-identical: **PASS**, max numeric difference `0`
- Max absolute free-response error (both implementations): `7.231752e-07`
  (tolerance `1.0e-04`: **PASS**)
- Max relative free-response error (both implementations): `1.730619e-06`
  (tolerance `1.0e-04`: **PASS**)
- Max absolute forced-response error (both implementations): `4.897609e-07`
  (tolerance `1.0e-04`: **PASS**)
- Max relative forced-response error (both implementations): `5.363940e-06`
  (tolerance `1.0e-04`: **PASS**)
- Optional interpreter check max numeric difference: `0` (tolerance `1e-12`: **PASS**)

CLI options: `--binary`, `--rebuild`, `--check-run`, `--abs-tol`, `--rel-tol`,
`--log`.

## Benchmark

```bash
python3 bench.py --warmup 2 --runs 11
```

Method: on the same machine, the prebuilt C binary (`build/newmark_c`) and the
Python reference (`python3 newmark.py`) are each run repeatedly on identical
inputs. Before timing, `bench.py` verifies both return code 0 and produce
identical raw stdout bytes; every timed run is re-checked for identical raw
stdout bytes. Timing is `time.perf_counter()` around `subprocess.run`,
including process startup, matching `benchmarks/run_benchmarks.py`. After 2
warmup runs per backend, 11 measured runs per backend are collected in
alternating order (even iterations Python first, odd iterations C first). The
report includes raw samples, min, max, mean, median, stdev, environment
metadata, commands, parameters, and output hash. Metadata also records the
Python implementation, `sys.prefix` / `sys.base_prefix`, virtualenv and
standard-Python flags (a venv or non-CPython run is explicitly labeled
non-standard in the report), git worktree dirty status, and SHA-256 hashes of
the sources, scripts, generated C, and binary. `bench.py` exits non-zero
unless the compiled Lateralus C median is strictly lower than the Python
median.

Environment recorded for the checked-in results
(`results/timing.json` / `results/timing.md`):

- Date (UTC): `2026-12-19T18:59:18.415991+00:00`
- Platform: `Linux-6.6.102-5.3.1.alnx4.x86_64-x86_64-with-glibc2.38` (`x86_64`)
- CPU: `Intel(R) Xeon(R) Platinum`
- Standard Python: `3.11.6` (`/usr/bin/python3`; CPython, `prefix=/usr`,
  `base_prefix=/usr`, `is_venv=False`, `standard_system_python=True`)
- C compiler: `gcc (GCC) 12.3.0 20230508 (Anolis OS 12.3.0-15)` (`gcc`)
- Repository commit: `e45f84e` (worktree dirty at measurement: `True`; source
  and artifact SHA-256 hashes are recorded in `results/timing.json`)
- Lateralus toolchain: this repository's `lateralus_lang` `3.2.0`
- Parameters: `M=1.0 C=0.4 K=4.0 DT=0.001 STEPS=500000 AMP=1.0 OMEGA=3.0`
- Output: 9 lines, Python stdout == Lateralus C stdout: `True`
  (sha256 `23034e198f83e5411db58588aaad7d1078f921902e00de1fa84eafdcba03afe5`)

Results (seconds, 11 measured runs each, median wall time):

| Backend | Median (s) | Min (s) | Mean (s) | Stdev (s) | Runs |
|---|---:|---:|---:|---:|---:|
| Python reference (`newmark.py`) | 0.449901 | 0.438926 | 0.447881 | 0.006900 | 11 |
| Lateralus C binary (`build/newmark_c`) | 0.013549 | 0.012969 | 0.013530 | 0.000319 | 11 |

Median speedup (Python / Lateralus C): **33.21x**. Conclusion: compiled
Lateralus C binary is faster than the standard Python reference on identical
inputs/outputs (**PASS**). Raw samples are in `results/timing.md` and
`results/timing.json`; wall times vary by machine and load, so rerun
`bench.py` locally to reproduce. Absolute paths inside the checked-in JSON
refer to the workspace where the benchmark ran.

## Notes

- **Original work / license**: both implementations and scripts were written
  for this task as original MIT-licensed work. The numerical method is the
  standard Newmark average-acceleration scheme.
- **Confirmation pending**: see [`STATUS.md`](STATUS.md). Do not present this
  as an approved or funded bounty claim. Before upstream submission, obtain
  maintainer confirmation, commit on a branch with the repository's required
  signed-off commit, and update the issue. This workspace intentionally leaves
  all changes uncommitted.
