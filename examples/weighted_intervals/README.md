# Weighted interval scheduling with a job limit

This example compares a 50-line Python program with the same workload compiled by the Lateralus C backend. It models a daily schedule where a worker can take at most K non-overlapping jobs. Finish times may tie.

## What the limit changes

Each job is a start, a finish and a positive payment. A job may start at the moment the previous one finishes. The aim is to maximize total pay without accepting more than K jobs.

| Job | Start | Finish | Pay |
|---|---:|---:|---:|
| A | 0 | 1 | 4 |
| B | 1 | 2 | 4 |
| C | 2 | 3 | 4 |
| D | 0 | 3 | 9 |

With two slots, D earns 9 and any two short jobs earn 8. With three slots, A + B + C earn 12. This is why simply taking two jobs from the unrestricted optimum gives the wrong answer.

## What to run

Use Linux with GCC including the undefined-behavior sanitizer, Python 3.10 or newer, and the Lateralus CLI on PATH or its Python package importable. The local check used the upstream Python CLI and compiler modules from [commit 76f829c](https://github.com/bad-antics/lateralus-lang/commit/76f829c08e3d1974fda4408d84c9caec3215d48c).

Run `python3 verify.py` from this directory. It builds into a temporary directory, checks correctness, then benchmarks the original programs. For a quick comparison with an installed CLI, use the commands below.

```sh
python3 schedule.py
lateralus c schedule.ltl -o schedule.c
gcc -std=gnu99 -O2 schedule.c -o schedule -lm
./schedule
```

Both programs print the total, then the sum of each day's pay multiplied by the day number.

```text
5294354
43385902210
```

## Method and limits

- The Python program is 50 physical lines including blank lines and documentation. Its solver expects finish-sorted positive-duration jobs. The Lateralus program uses fixed local arrays for up to 24 generated jobs per day. It is a port of this benchmark workload. It has no general file input interface.
- Both generate the same 16,384 synthetic days of 24 jobs. The job limit cycles through 2, 3, 4, 5, 6, 7, 8 and 1. Integer seeds stay positive and within signed 64-bit arithmetic for this workload. Job end times are already sorted and include ties.
- For each job, binary search counts earlier compatible jobs. At each limit, compare skipping the current job with taking it plus the best compatible prefix under one fewer slot. Only two rows are needed. Runtime per day is O(n log n + n min(K,n)) and extra space is O(n).

## Independent validation

The local checks covered **19,499 cases**. They use a separate clock-based solver that reads the jobs in reverse order, groups them by start time and counts backwards. At each tick it can wait, or accept an available job and jump to its end. This avoids both the finish-order search and the prefix calculation in the two benchmark programs.

| Cases | Inputs | Reference for correctness |
|---:|---|---|
| 35 | Six fixed schedules at different job limits, including the four-job example, ties, endpoint matches and total pay beyond 32 bits | Exhaustive enumeration plus the clock solver |
| 3,080 | Forty seeds, job counts from 0 through 10, and all limits from 0 through n + 1 | Exhaustive enumeration plus the clock solver |
| 16,384 | Generated 24-job days, checked individually | Clock solver |

For the fixed schedules, the verifier substitutes only the job input block in a temporary copy of the Lateralus source and supplies a test entry point. For generated days it replaces only the entry point. Both checks use GCC checks for undefined behavior and array bounds. The programs used for timings are unmodified. These checks establish agreement on these synthetic inputs.

## Timing and reproducibility

The verifier builds outside the timer, checks both programs' output and performs one warm-up per program. It then alternates the launch order across seven timed runs per program. The time includes process startup, job generation, solving and output.

On Linux x86-64 with CPython 3.13.5, Lateralus 3.2.0 and GCC 14.2 at `-O2`, median process wall times were **1.103183 s** in Python and **0.028387 s** for the compiled port. The ratio of medians was 38.86x for this workload on this machine. See [the individual runs](results.txt) for timing variation.

Run `python3 verify.py` to repeat the checks. The verifier uses the repository's Python module when run in a checkout. It can also use an installed CLI if the example directory is copied elsewhere.
