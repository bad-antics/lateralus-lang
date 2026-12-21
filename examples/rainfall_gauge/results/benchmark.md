# Rainfall Gauge Benchmark Results

Issue: https://github.com/bad-antics/lateralus-lang/issues/2195
Run (UTC): 2026-12-19T19:57:44+00:00

## Environment

- Platform: Linux-6.6.102-5.3.1.alnx4.x86_64-x86_64-with-glibc2.38 (x86_64)
- CPU count: 4
- Python: 3.11.6 (/usr/bin/python3)
- gcc: gcc (GCC) 12.3.0 20230508 (Anolis OS 12.3.0-15)
- Lateralus: lateralus-lang 3.2.0

## Methodology

- Input: deterministic readings `[0, 3, 5, 0, 2]` in tenths_of_a_millimeter (embedded in both programs).
- Warmup runs per implementation: 3
- Measured runs per implementation: 21
- Timing: `time.perf_counter()` around `subprocess.run` (time.perf_counter wrapping subprocess.run(capture_output=True)), includes process startup; alternating order.
- Compilation is outside the timer; compile durations are recorded separately.
  Lateralus compile commands: `/usr/bin/python3 -m lateralus_lang c /workspace/output/a400474a3ea9/work/repo/examples/rainfall_gauge/rainfall_gauge.ltl -o /tmp/rainfall_gauge_build_ajm_21zn/rainfall_gauge.c`; `gcc -O2 -std=c99 -o /tmp/rainfall_gauge_build_ajm_21zn/rainfall_gauge_c /tmp/rainfall_gauge_build_ajm_21zn/rainfall_gauge.c -lm`
- Compile duration (separate, excluded): 0.418546 s (transpile 0.229755 s, gcc 0.188791 s)

## Results (end-to-end wall time, seconds)

| Implementation | Runs | Median | Min | Max | Mean |
|---|---|---|---|---|---|
| Python reference | 21 | 0.052250 | 0.047616 | 0.055009 | 0.051910 |
| Compiled Lateralus | 21 | 0.001368 | 0.001231 | 0.002362 | 0.001438 |

### Raw samples (seconds)

| Run | Python reference | Compiled Lateralus |
|---|---|---|
| 1 | 0.049488 | 0.001429 |
| 2 | 0.051853 | 0.001286 |
| 3 | 0.054060 | 0.001419 |
| 4 | 0.048612 | 0.001286 |
| 5 | 0.048470 | 0.001515 |
| 6 | 0.052250 | 0.001357 |
| 7 | 0.052654 | 0.001454 |
| 8 | 0.054914 | 0.001664 |
| 9 | 0.051752 | 0.001368 |
| 10 | 0.050582 | 0.001274 |
| 11 | 0.054677 | 0.001338 |
| 12 | 0.053994 | 0.001326 |
| 13 | 0.055009 | 0.001386 |
| 14 | 0.052353 | 0.001231 |
| 15 | 0.052053 | 0.001359 |
| 16 | 0.054625 | 0.001719 |
| 17 | 0.053623 | 0.001409 |
| 18 | 0.048826 | 0.002362 |
| 19 | 0.049199 | 0.001377 |
| 20 | 0.053494 | 0.001315 |
| 21 | 0.047616 | 0.001314 |

## Output equality

- Outputs match byte-for-byte: True
- Saved outputs: `examples/rainfall_gauge/results/output_python.txt` and `examples/rainfall_gauge/results/output_lateralus_c.txt`

## Verdict

- Compiled port wins on median wall time: True
- Python median: 0.052250 s; Compiled Lateralus median: 0.001368 s; speedup 38.19x
- Issue performance condition for submission met: True
- Compiled Lateralus port beat the Python reference on median end-to-end wall time, so the issue's performance condition for submission is met.

Note: end-to-end wall time includes process startup and the workload is small (5 readings), consistent with the issue's measurement definition.
