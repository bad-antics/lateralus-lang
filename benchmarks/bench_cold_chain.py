"""Compare the cold-chain Python reference with the compiled Lateralus port.

Usage:
    python benchmarks/bench_cold_chain.py [path-to-compiled-lateralus-binary]

Both programs build the same 1,000,000-reading fixture, run the full
summarize_excursions function and print the same checksum. Compilation and
warm-up are excluded from the timings; medians are over 7 timed subprocesses.
"""

import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "benchmarks" / "reference" / "cold_chain.py"
DEFAULT_BINARY = ROOT / "examples" / "generated" / "cold_chain.exe"


def timed_run(cmd):
    start = time.perf_counter()
    done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True)
    return time.perf_counter() - start, done.stdout.strip()


def main():
    binary = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_BINARY
    if not binary.exists():
        raise SystemExit(f"compiled Lateralus binary not found: {binary}")
    python_cmd = [sys.executable, str(REFERENCE)]
    lateralus_cmd = [str(binary)]
    # Warm up both executables before timing.
    _, py_out = timed_run(python_cmd)
    _, ltl_out = timed_run(lateralus_cmd)
    if py_out != ltl_out:
        raise SystemExit(f"OUTPUT MISMATCH\npython:    {py_out}\nlateralus: {ltl_out}")
    py_times = []
    ltl_times = []
    for _ in range(7):
        elapsed, out = timed_run(python_cmd)
        if out != py_out:
            raise SystemExit("Python output changed between runs")
        py_times.append(elapsed)
        elapsed, out = timed_run(lateralus_cmd)
        if out != ltl_out:
            raise SystemExit("Lateralus output changed between runs")
        ltl_times.append(elapsed)
    py_median = statistics.median(py_times)
    ltl_median = statistics.median(ltl_times)
    print("checksum:", py_out)
    print(f"python median:    {py_median * 1000:.1f} ms  ({', '.join(f'{x*1000:.1f}' for x in py_times)})")
    print(f"lateralus median: {ltl_median * 1000:.1f} ms  ({', '.join(f'{x*1000:.1f}' for x in ltl_times)})")
    print(f"speedup: {py_median / ltl_median:.2f}x")


if __name__ == "__main__":
    main()
