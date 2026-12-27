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
    if iters <= 0:
        raise ValueError("iters must be greater than 0")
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

    if args.iters <= 0:
        print(f"Error: --iters must be greater than 0 (got {args.iters}).", file=sys.stderr)
        return 1

    RESULTS.mkdir(parents=True, exist_ok=True)
    selected = args.filter.split(",") if args.filter else BENCHMARKS
    backends = [b.strip() for b in args.backends.split(",")]

    results = {}
    for bench in selected:
        print(f"\n--- Running benchmark: {bench} ---")
        bench_results = {}

        # Reference python output for verification
        ref_cmd = [sys.executable, str(REF / "bench.py"), bench]
        try:
            _, ref_out = time_cmd(ref_cmd)
        except Exception as e:
            print(f"  [SKIP] Python reference failed: {e}")
            continue

        for backend in backends:
            cmd = None
            if backend == "python":
                cmd = ref_cmd
            elif backend == "node" and have("node"):
                cmd = ["node", str(REF / "bench.js"), bench]
            elif backend == "lateralus":
                src = SRC / f"{bench}.ltl"
                cmd = [sys.executable, "-m", "lateralus_lang", "run", str(src)]
            elif backend == "lateralus-c99":
                try:
                    bin_path = build_c99(bench)
                    cmd = [str(bin_path)]
                except Exception as e:
                    print(f"  [SKIP] lateralus-c99 ({bench}): {e}")
                    continue
            else:
                if backend not in ("node",):
                    print(f"  [UNKNOWN/UNAVAILABLE] backend: {backend}")
                continue

            print(f"  Measuring {backend}...", end="", flush=True)
            try:
                m = measure(cmd, warmup=args.warmup, iters=args.iters)
                if m["output"] != ref_out:
                    print(f" MISMATCH!\nExpected: {ref_out!r}\nGot:      {m['output']!r}")
                    return 1
                bench_results[backend] = {
                    "min": m["min"],
                    "median": m["median"],
                    "mean": m["mean"],
                    "samples": m["samples"],
                }
                print(f" median={m['median']:.3f}s, min={m['min']:.3f}s")
            except Exception as e:
                print(f" ERROR: {e}")

        if bench_results:
            results[bench] = bench_results

    if not results:
        print("Error: No benchmarks were successfully run.", file=sys.stderr)
        return 1

    json_path = Path(args.json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nWrote results to {json_path}")

    # Generate Markdown table
    md_path = json_path.with_suffix(".md")
    lines = ["# Benchmark Results\n", "| Benchmark | Backend | Median (s) | Min (s) |", "|---|---|---|---|"]
    for bench, backends_data in results.items():
        for backend, data in backends_data.items():
            lines.append(f"| {bench} | {backend} | {data['median']:.4f} | {data['min']:.4f} |")
    md_path.write_text("\n".join(lines) + "\n")
    print(f"Wrote Markdown table to {md_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())