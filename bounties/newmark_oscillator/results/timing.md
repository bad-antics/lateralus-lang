# Newmark Oscillator Benchmark Results

- Date (UTC): 2026-12-19T18:59:18.415991+00:00
- Platform: Linux-6.6.102-5.3.1.alnx4.x86_64-x86_64-with-glibc2.38 (x86_64)
- CPU: Intel(R) Xeon(R) Platinum
- Standard Python: 3.11.6 (`/usr/bin/python3`; implementation=cpython, prefix=/usr, base_prefix=/usr)
- C compiler: gcc (GCC) 12.3.0 20230508 (Anolis OS 12.3.0-15) (`gcc`)
- Repo commit: e45f84e (worktree dirty at measurement: True)
- Source sha256: newmark.py `dd6958193a599b214e9ce92da061116ed36f30305fcf136d0634f6e68cdf886b` · newmark.ltl `a0d4d880461c7133e3cc260106770f06ffc7b781ef254bf6248f8cd061524bda`
- Generated C / binary sha256: `c704bdaeeeb9c9f7a4c9ffb2028811b3fe9fdf62f9fd3c6ba03625d746de02f0` / `f6ec7acd836e198dcedf1433bff209fdceb634e3b64c02709a69905a6fe5ec31`
- Lateralus transpile command: `/usr/bin/python3 -m lateralus_lang c /workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/newmark.ltl -o /workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/build/newmark.c`
- C compile command: `gcc -O2 -std=c99 -ffp-contract=off -o /workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/build/newmark_c /workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/build/newmark.c -lm`
- Run commands: Python `/usr/bin/python3 /workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/newmark.py` · Lateralus C `/workspace/output/e6335576b9ef/work/repo/bounties/newmark_oscillator/build/newmark_c`
- Warmup runs: 2 · Measured runs: 11 · Metric: median wall time via `time.perf_counter()` around `subprocess.run` (includes process startup, matching `benchmarks/run_benchmarks.py`)
- Output: 9 lines, Python stdout == Lateralus C stdout: True (sha256 `23034e198f83e5411db58588aaad7d1078f921902e00de1fa84eafdcba03afe5`)
- Parameters: M=1.0 C=0.4 K=4.0 DT=0.001 STEPS=500000 AMP=1.0 OMEGA=3.0

| Backend | Median (s) | Min (s) | Mean (s) | Stdev (s) | Runs |
|---|---:|---:|---:|---:|---:|
| Python reference (`newmark.py`) | 0.449901 | 0.438926 | 0.447881 | 0.006900 | 11 |
| Lateralus C binary (`build/newmark_c`) | 0.013549 | 0.012969 | 0.013530 | 0.000319 | 11 |

Median speedup (Python / Lateralus C): **33.21x**

Raw samples (seconds):

- Python reference: 0.452774, 0.451394, 0.456924, 0.454125, 0.440028, 0.449901, 0.455251, 0.439926, 0.440486, 0.446962, 0.438926
- Lateralus C binary: 0.013796, 0.013331, 0.013663, 0.013566, 0.013549, 0.014213, 0.013371, 0.013606, 0.012969, 0.013518, 0.013251

Conclusion: compiled Lateralus C binary is faster than the standard Python reference on identical inputs/outputs (PASS).
