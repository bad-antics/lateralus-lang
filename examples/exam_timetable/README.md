# Incremental exam timetable scoring (Python reference + Lateralus port)

This directory contains a compact Python reference implementation of incremental
exam timetable scoring and Lateralus ports of the same algorithm, including a
reusable stdin-driven tool for arbitrary legal synthetic cases. The fixed
benchmark uses one synthetic case and the same deterministic sequence of
candidate moves in both languages, printing the same seven integers, one per
line; an optional untimed per-move verification mode is also available.

No real pupil or candidate data is used or required; all case data is synthetic
and fixed-seed.

## Deliverable status: provisional prototype

This directory is a **provisional prototype**, not a maintainer-accepted or
completed port. The issue did not include an existing Python reference
implementation, so `reference.py` is a proposed baseline written for this task
(see [Baseline provenance](#baseline-provenance) and [Bounty status (pending
confirmation)](#bounty-status-pending-confirmation)). This work does not claim
completed port acceptance; the baseline, acceptance criteria, bounty funding,
AI-assistance eligibility, and scope are pending maintainer confirmation.

## Semantics

- Exams are indexed `0 .. n_exams - 1`; periods are indexed `0 .. n_periods - 1`.
- Pairs are unique `(a, b)` with `a < b` that share candidates.
- `clash(a, b)` is `1` iff `period[a] == period[b]`, else `0`.
- `back_to_back(a, b)` is `1` iff `|period[a] - period[b]| == 1`, else `0`.
  A pair in the same period counts as a clash only, not as back-to-back.
- A move is `(exam, new_period)`. It is legal iff both indices are in range.
- An illegal move is rejected: state is unchanged and no pairs are checked.
- A legal move to the current period is a legal no-op: it is applied, no pairs
  are checked, and both deltas are `0`.
- Otherwise the incremental path inspects **only** the pairs incident to `exam`:
  for each such pair it adds
  `is_clash(new_period, other_period) - is_clash(old_period, other_period)` and
  `is_back_to_back(new_period, other_period) - is_back_to_back(old_period, other_period)`.
- A full rescore over every pair is used independently to check the
  incrementally maintained totals.

## Files

| File | Purpose |
|---|---|
| `reference.py` | Compact Python reference: data structures, incremental `score_move`, independent `full_score`, deterministic move generator, `run_checked` per-move verifier, shared stdin parser (`--stdin`), CLI output. |
| `exam_timetable.ltl` | Lateralus port of the fixed benchmark: scalar helpers, fixed-capacity CSR adjacency arrays, same LCG move sequence, incremental scoring, final full-rescore self-check, optional untimed per-move verification (`verify_each = 1` in a temporary copy), same seven-line output. |
| `exam_timetable_tool.ltl` | Reusable input-driven Lateralus tool: reads arbitrary legal synthetic cases (pairs, initial periods, candidate moves) from stdin via `extern fn getchar()`, uses the same incremental scoring and self-check, optional `verify_each` header flag. Capacity: `n_exams <= 32`, `n_pairs <= 192`. |
| `run_timing.py` | Stdlib-only timing harness: builds via `lateralus c` + `gcc` in a temp dir, checks byte-identical output, interleaves backend order across fresh-process wall-clock samples, writes `TIMING.md`. |
| `TIMING.md` | Generated timing report with all samples, measurement order, environment, and compile-excluded statement. |
| `README.md` | This file. |

## Output contract

Both default benchmark executables print exactly seven integers, one per line
(the reusable stdin tool follows the same contract at `verify_each = 0`):

1. final incremental clash count
2. final incremental back-to-back count
3. `pairs_checked` (total incident pairs visited across legal non-no-op moves)
4. `moves_applied` (legal moves, including no-ops)
5. `moves_rejected` (illegal moves)
6. `self_check_failures` (0 when final full rescore matches incremental totals)
7. move-stream checksum

When the optional untimed per-move verification mode is enabled (`verify_each =
1`), both ports print two extra lines after the seven above:

8. `step_mismatches` (0 when the incremental totals matched an independent full
   rescore after every move)
9. `step_digest` (rolling digest of the incremental totals at each step:
   `digest = (digest * 1000003 + clashes * 1009 + back_to_back) % 1000000007`,
   starting from `0`)

For the default 50,000-move synthetic benchmark both ports print:

```text
21
30
426367
41624
8376
0
183456675
```

## Deterministic move sequence

Both ports share the same generator constants: LCG modulus `2147483648`,
multiplier `1103515245`, increment `12345`, seed `20261220`. Each move draws
twice:

```text
exam = state % (n_exams + 2) - 1
new_period = state % (n_periods + 1)
```

The stream includes out-of-range candidates (illegal moves) and same-period
no-ops. Its checksum uses `checksum = (checksum * 131 + (exam + 1) * 1000 +
new_period) % 1000000007`, starting from `0`.

The benchmark case is `n_exams = 30`, `n_periods = 8`, `n_pairs = 180`,
`n_moves = 50000`. The pair lists and initial periods are fixed synthetic
literals in `reference.py` (`PAIR_A`, `PAIR_B`, `INITIAL_PERIODS`) and are
mirrored as literals in `exam_timetable.ltl`; tests parse both and compare them.

With `verify_each = 1` in a temporary copy of `exam_timetable.ltl`, the
benchmark prints `step_mismatches = 0` and `step_digest = 866131609`, matching
`reference.py`'s `run_checked`. A test also injects a temporary mid-run error
that is cancelled before the final full rescore (`self_check_failures = 0`)
and confirms that the per-move verification reports it (`step_mismatches > 0`).

## Reusable stdin tool (arbitrary synthetic cases)

`exam_timetable_tool.ltl` is an input-driven Lateralus port compiled with the
same `lateralus c` + `gcc` flow. It reads a case from stdin as
whitespace-separated integers:

```text
n_exams n_periods n_pairs n_moves verify_each
n_pairs * (a b)        pair endpoints
n_exams * (period)     initial period per exam
n_moves * (exam new_period)   candidate moves
```

`reference.py --stdin` accepts the same input format and produces the same
output, so another legal synthetic exam-pair/initial-period/move sequence can be
fed to both programs without modifying either source file. The tool reserves
fixed-capacity arrays for `n_exams <= 32` and `n_pairs <= 192`; header
`n_exams`/`n_pairs` outside that envelope (as well as negative counts or an
invalid `verify_each`) are rejected with exit code `1`. Set the `verify_each`
header field to `1` to enable the untimed per-move verification output (nine
lines). The test suite feeds an explicit second small synthetic case, a random
synthetic case, and a benchmark prefix to the compiled tool and compares each
run byte-for-byte with `reference.py --stdin`.

## Running

From the repository root:

```bash
# Python reference (7 integers)
python examples/exam_timetable/reference.py

# Lateralus interpreter
python -m lateralus_lang run examples/exam_timetable/exam_timetable.ltl

# Transpile to C and compile with gcc
python -m lateralus_lang c examples/exam_timetable/exam_timetable.ltl -o /tmp/exam_timetable.c
gcc -O2 -std=c99 -o /tmp/exam_timetable /tmp/exam_timetable.c -lm
/tmp/exam_timetable

# Reusable input-driven tool (compile once, feed a synthetic case on stdin)
python -m lateralus_lang c examples/exam_timetable/exam_timetable_tool.ltl -o /tmp/exam_timetable_tool.c
gcc -O2 -std=c99 -o /tmp/exam_timetable_tool /tmp/exam_timetable_tool.c -lm
/tmp/exam_timetable_tool < case.txt
python examples/exam_timetable/reference.py --stdin < case.txt

# Tests
python -m pytest tests/test_exam_timetable.py -v

# Regenerate TIMING.md (9 timed runs + 2 warmup per backend)
python examples/exam_timetable/run_timing.py
```

If the `lateralus` console script is available, `lateralus c ...` / `lateralus
run ...` work too; `run_timing.py` resolves it and prepends the repository root
to `PYTHONPATH` so this checkout's `lateralus_lang` package is used.

## Timing summary

See [`TIMING.md`](TIMING.md) for the full report: input sequence, compile
commands with exit code and duration (explicitly excluded from timing),
per-run samples, summary statistics, and environment.

Latest recorded run in this sandbox (9 timed samples per backend, 2 warmups,
fresh process per sample, compilation excluded, backend order interleaved and
alternated each round, actual subprocess working directory recorded as the
repository root):

| Backend | min (s) | median (s) | mean (s) | stdev (s) |
|---|---:|---:|---:|---:|
| `python` (`reference.py`) | 0.346496 | 0.352706 | 0.354661 | 0.007266 |
| `lateralus-c` (`gcc -O2 -std=c99`) | 0.004174 | 0.004424 | 0.004452 | 0.000244 |

Median ratio: about 79.7x. Absolute values depend on the machine; regenerate
`TIMING.md` with `run_timing.py` on your own environment if needed.

## Synthetic data provenance

- All inputs are synthetic: `PAIR_A`, `PAIR_B`, `INITIAL_PERIODS` were generated
  offline with Python's `random.Random(20261220)` (sorted sample of 180 unique
  pairs out of `C(30, 2)`, and 30 initial periods in `0..7`).
- The same literals are embedded in `reference.py` and `exam_timetable.ltl`.
- No real pupil, candidate, school, or exam-board data is included.

## Bounty status (pending confirmation)

GitHub issue #2047 (`[bounty] Python port — incremental exam timetable
scoring`) asked the maintainers three questions. As of 2026-12-20 the issue has
no maintainer reply (0 comments), so the following are **pending / unconfirmed**:

1. Whether the recurring $25 bounty is still funded and payable — **pending
   confirmation**.
2. Whether an AI-assisted implementation is eligible for the bounty —
   **pending confirmation**.
3. Whether this scope is available / wanted as-is — **pending confirmation**.

No pull request has been submitted. No PR will be opened before maintainer
confirmation; this work is kept uncommitted/unsubmitted in the working tree.

## Baseline provenance

The issue and the repository did not include an existing Python reference
implementation of incremental exam timetable scoring. The `reference.py` in
this directory is therefore a **proposed baseline** written for this prototype,
with the semantics documented above; it has not been approved by maintainers.
This deliverable is provisional and does not claim completed port acceptance
until maintainer confirmation of the baseline and scope. If a maintainer
supplies a different baseline, `reference.py`, `exam_timetable.ltl`,
`exam_timetable_tool.ltl`, and their tests should be aligned to it.
