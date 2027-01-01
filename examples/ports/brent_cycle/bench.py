"""Reproducible wall-time benchmark: Python reference vs Lateralus C99 backend."""

from __future__ import annotations

import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY_FILE = HERE / "brent_cycle.py"
LTL_FILE = HERE / "brent_cycle.ltl"

WARMUPS = 2
RUNS = 9


def measure(cmd: list[str], out_path: Path) -> tuple[list[float], str]:
    """Run cmd WARMUPS + RUNS times, returning timed wall durations and stdout."""
    for _ in range(WARMUPS):
        with out_path.open("wb") as fout:
            subprocess.run(cmd, stdout=fout, check=True)

    times: list[float] = []
    for _ in range(RUNS):
        start = time.perf_counter()
        with out_path.open("wb") as fout:
            subprocess.run(cmd, stdout=fout, check=True)
        times.append(time.perf_counter() - start)

    output = out_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    return times, output


def main() -> int:
    """Compile the Lateralus port to C99, verify parity, and report timings."""
    lateralus_bin = HERE.parents[2] / ".venv" / "bin" / "lateralus"
    lateralus_cmd = str(lateralus_bin) if lateralus_bin.exists() else "lateralus"

    with tempfile.TemporaryDirectory(prefix="brent_cycle_bench_") as tmp:
        tmp_dir = Path(tmp)
        c_file = tmp_dir / "brent_cycle.c"
        exe_file = tmp_dir / ("brent_cycle.exe" if os.name == "nt" else "brent_cycle")
        py_out = tmp_dir / "py.out"
        c_out = tmp_dir / "c.out"

        subprocess.run([lateralus_cmd, "c", str(LTL_FILE), "-o", str(c_file)], check=True)
        subprocess.run(["gcc", "-O2", "-std=c99", str(c_file), "-o", str(exe_file)], check=True)

        py_times, py_text = measure([sys.executable, str(PY_FILE)], py_out)
        c_times, c_text = measure([str(exe_file)], c_out)

    if py_text != c_text:
        print("MISMATCH between Python and Lateralus C99 output!", file=sys.stderr)
        print("Python:", repr(py_text), file=sys.stderr)
        print("C99:   ", repr(c_text), file=sys.stderr)
        return 1

    py_med = statistics.median(py_times) * 1000.0
    c_med = statistics.median(c_times) * 1000.0
    speedup = py_med / c_med if c_med > 0 else float("inf")

    print(f"Output (byte-identical): {py_text.strip().splitlines()}")
    print(f"Runs: {RUNS} (after {WARMUPS} warmups)")
    print(f"Python reference : median {py_med:7.2f} ms (min {min(py_times)*1000:.2f}, max {max(py_times)*1000:.2f})")
    print(f"Lateralus -> C99 : median {c_med:7.2f} ms (min {min(c_times)*1000:.2f}, max {max(c_times)*1000:.2f})")
    print(f"Speedup          : {speedup:.2f}x faster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
