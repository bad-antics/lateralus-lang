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
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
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
        capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"transpile failed: {proc.stderr}")
    # Compile
    proc = subprocess.run(
        ["gcc", "-O2", "-o", str(bin_out), str(c_out), "-lm"],
        capture_output=True, text=True, encoding="utf-8",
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


def run_backend(backend: str, bench: str, iters: int, warmup: int) -> dict | None:
    if backend == "lateralus":
        src = SRC / f"{bench}.ltl"
        cmd = [sys.executable, "-m", "lateralus_lang", "run", str(src)]
    elif backend == "lateralus-c99":
        try:
            bin_path = build_c99(bench)
        except RuntimeError as e:
            print(f"  [skip] lateralus-c99/{bench}: {e}")
            return None
        cmd = [str(bin_path)]
    elif backend == "python":
        ref = REF / "bench.py"
        cmd = [sys.executable, str(ref), bench]
    elif backend == "node":
        ref = REF / "bench.js"
        if not have("node"):
            print("  [skip] node not found")
            return None
        cmd = ["node", str(ref), bench]
    else:
        raise ValueError(f"unknown backend {backend}")

    try:
        return measure(cmd, warmup=warmup, iters=iters)
    except Exception as e:
        print(f"  [fail] {backend}/{bench}: {e}")
        return None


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

    results = {}
    expected_outputs = {}

    for bench in selected:
        print(f"\n--- {bench} ---")
        results[bench] = {}
        for b in backends:
            print(f"  running {b}...", end="", flush=True)
            res = run_backend(b, bench, args.iters, args.warmup)
            if res is not None:
                print(f" min={res['min']:.4f}s, median={res['median']:.4f}s")
                results[bench][b] = res
                out = res["output"]
                if bench not in expected_outputs:
                    expected_outputs[bench] = out
                elif expected_outputs[bench] != out:
                    print(f"  WARNING: output mismatch for {bench} on {b}!")
                    print(f"    expected: {expected_outputs[bench]!r}")
                    print(f"    got:      {out!r}")
            else:
                print()

    # Save JSON results
    json_path = Path(args.json)
    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved JSON results to {json_path}")

    # Generate Markdown table
    md_lines = [
        "# Benchmark Results",
        "",
        f"Generated with `--iters {args.iters} --warmup {args.warmup}`.",
        "",
        "Times are in seconds (**median** / min of N runs; lower is better).",
        "",
    ]

    # Table header
    headers = ["Benchmark"] + backends
    md_lines.append("| " + " | ".join(headers) + " |")
    md_lines.append("|" + "|".join(["---"] * len(headers)) + "|")

    for bench in selected:
        row = [bench]
        b_res = results.get(bench, {})
        # Find baseline python median for speedup if available
        py_med = b_res.get("python", {}).get("median")

        for b in backends:
            if b in b_res:
                med = b_res[b]["median"]
                mn = b_res[b]["min"]
                cell = f"{med:.4f}s (min {mn:.4f}s)"
                if py_med and b != "python" and med > 0:
                    ratio = py_med / med
                    if ratio >= 1.0:
                        cell += f" *({ratio:.1f}× py)*"
                    else:
                        cell += f"*({1/ratio:.1f}× slower)*"
                row.append(cell)
            else:
                row.append("—")
        md_lines.append("| " + " | ".join(row) + " |")

    md_path = RESULTS / "results.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Saved Markdown report to {md_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())