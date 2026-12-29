#!/usr/init/env python3
# -*- coding: utf-8 -*-
"""Cross-language benchmark harness for Lateralus vs Python vs Node.js.

Runs each benchmark N times per backend, reports median + min wall time,
writes results.json plus a Markdown table.
"""
from __future__ import annotations

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
REF = ROOT / "reference"
RESULTS = ROOT / "results"
BUILD = ROOT / "build"

BENCHMARKS = ["fib", "sieve", "mandelbrot", "binary_trees", "nbody"]


def time_cmd(cmd: list[str], *, timeout: float = 120.0) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(
            f"{cmd!r} failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
        )
    # Guarantee no zero or negative elapsed times due to high-precision timer ticks
    # landing on the same clock cycle, which would otherwise lead to division by zero
    # or Infinity in metrics calculation.
    if elapsed <= 0.0:
        elapsed = 1e-9
    return elapsed, proc.stdout.strip()


def build_c99(bench: str) -> Path:
    """Transpile .ltl → .c and compile with gcc -O2. Returns binary path.

    Raises RuntimeError on any stage failure so the harness can skip cleanly.
    """
    BUILD.mkdir(parents=True, exist_ok=True)
    src = SRC / f"{bench}.ltl"
    c_out = BUILD / f"{bench}.c"
    bin_out = BUILD / f"{bench}_c99"
    # Transpile
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(c_out)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"transpile failed: {proc.stderr}")
    # Compile
    proc = subprocess.run(
        ["gcc", "-O2", "-o", str(bin_out), str(c_out), "-lm"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gcc failed: {proc.stderr.splitlines()[0] if proc.stderr else '?'}")
    return bin_out


def measure(cmd: list[str], *, warmup: int, iters: int) -> dict:
    # Warmup
    for _ in range(warmup):
        time_cmd(cmd)
    # Measured
    samples = []
    output = ""
    for _ in range(iters):
        t, out = time_cmd(cmd)
        if t <= 0.0:
            t = 1e-9
        samples.append(t)
        output = out
    return {
        "min": min(samples),
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "samples": samples,
        "output": output,
    }


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--filter", default=None, help="comma-separated bench names")
    ap.add_argument("--backends", default="lateralus,lateralus-c99,python,node")
    ap.add_argument("--json", default=str(RESULTS / "results.json"))
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    selected = args.filter.split(",") if args.filter else BENCHMARKS
    backends = [b.strip() for b in args.backends.split(",")]

    results_data = {
        "timestamp": time.time(),
        "benchmarks": {}
    }

    for bench in selected:
        results_data["benchmarks"][bench] = {}
        src_file = SRC / f"{bench}.ltl"
        if not src_file.exists():
            print(f"Skipping {bench}: source not found at {src_file}", file=sys.stderr)
            continue

        for backend in backends:
            cmd = None
            if backend == "lateralus":
                cmd = [sys.executable, "-m", "lateralus_lang", "run", str(src_file)]
            elif backend == "lateralus-c99":
                try:
                    bin_path = build_c99(bench)
                    cmd = [str(bin_path)]
                except RuntimeError as e:
                    print(f"Skipping {backend} for {bench}: {e}", file=sys.stderr)
                    continue
            elif backend == "python":
                ref_py = REF / f"{bench}.py"
                if ref_py.exists():
                    cmd = [sys.executable, str(ref_py)]
            elif backend == "node":
                ref_js = REF / f"{bench}.js"
                if ref_js.exists() and have("node"):
                    cmd = ["node", str(ref_js)]

            if not cmd:
                continue

            print(f"Running benchmark: {bench} [{backend}]...")
            try:
                metrics = measure(cmd, warmup=args.warmup, iters=args.iters)
                results_data["benchmarks"][bench][backend] = metrics
            except Exception as e:
                print(f"Error running {bench} on {backend}: {e}", file=sys.stderr)

    json_path = Path(args.json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2)

    print(f"Benchmark results successfully written to {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())