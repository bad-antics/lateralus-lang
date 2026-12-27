#!/usr/bin/env python3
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
    return elapsed, proc.stdout.strip()


def build_c99(bench: str) -> Path:
    """Transpile .ltl → .c and compile with gcc -O2. Returns binary path.

    Raises RuntimeError on any stage failure so the harness can skip cleanly.
    """
    BUILD.mkdir(parents=True, exist_ok=True)
    src = SRC / f"{bench}.ltl"
    c_out = BUILD / f"{bench}.c"
    bin_out = BUILD / f"{bench}_c99"
    
    # Optional optimization step if Optimizer is available
    try:
        from lateralus_lang.optimizer import Optimizer
        with open(src, "r", encoding="utf-8") as f:
            source_code = f.read()
        optimized_code = Optimizer.optimize(source_code)
        opt_src = BUILD / f"{bench}_opt.ltl"
        with open(opt_src, "w", encoding="utf-8") as f:
            f.write(optimized_code)
        target_src = opt_src
    except (ImportError, Exception):
        target_src = src

    # Transpile
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(target_src), "-o", str(c_out)],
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
    backends = args.backends.split(",")

    results = {}
    for bench in selected:
        results[bench] = {}
        src = SRC / f"{bench}.ltl"
        ref_py = REF / "bench.py"

        backend_cmds = {
            "lateralus": [sys.executable, "-m", "lateralus_lang", "run", str(src)],
            "python": [sys.executable, str(ref_py), bench],
            "node": ["node", str(REF / "bench.js"), bench] if (REF / "bench.js").exists() else None,
        }

        if "lateralus-c99" in backends:
            try:
                bin_path = build_c99(bench)
                backend_cmds["lateralus-c99"] = [str(bin_path)]
            except RuntimeError as e:
                print(f"Skipping lateralus-c99 for {bench}: {e}")

        for b_name in backends:
            if b_name not in backend_cmds or backend_cmds[b_name] is None:
                continue
            cmd = backend_cmds[b_name]
            print(f"Running {bench} [{b_name}]...", flush=True)
            try:
                m = measure(cmd, warmup=args.warmup, iters=args.iters)
                results[bench][b_name] = m
            except Exception as e:
                print(f"  Error running {b_name}: {e}")

    with open(args.json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"Results written to {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())