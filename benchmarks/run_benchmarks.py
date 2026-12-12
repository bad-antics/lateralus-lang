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
    # Warmup
    for _ in range(warmup):
        time_cmd(cmd)
    # Measured
    samples = []
    outputs = []
    for _ in range(iters):
        t, out = time_cmd(cmd)
        samples.append(t)
        outputs.append(out)
    
    # Verify all iterations produced identical outputs; if inconsistent, invalidate output.
    if outputs and all(o == outputs[0] for o in outputs):
        output = outputs[0]
    else:
        output = None

    res = {
        "min": min(samples),
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "samples": samples,
    }
    if output is not None:
        res["output"] = output
    return res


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
        print(f"=== {bench} ===")
        bench_results = {}

        # 1. Run reference Python to get expected output
        try:
            t, ref_out = time_cmd([sys.executable, str(REF / "bench.py"), bench])
            print(f"  reference (Python): {ref_out} ({t:.3f}s)")
        except Exception as e:
            print(f"  reference failed: {e}")
            continue

        for backend in backends:
            cmd = None
            if backend == "python":
                cmd = [sys.executable, str(REF / "bench.py"), bench]
            elif backend == "node":
                if have("node"):
                    cmd = ["node", str(REF / "bench.js"), bench]
            elif backend == "lateralus":
                if have("lateralus") or (SRC / f"{bench}.ltl").exists():
                    cmd = [sys.executable, "-m", "lateralus_lang", "run", str(SRC / f"{bench}.ltl")]
            elif backend == "lateralus-c99":
                try:
                    bin_path = build_c99(bench)
                    cmd = [str(bin_path)]
                except Exception as e:
                    print(f"  {backend}: skipped ({e})")
                    continue

            if not cmd:
                continue

            try:
                m = measure(cmd, warmup=args.warmup, iters=args.iters)
                m["reference_output"] = ref_out
                bench_results[backend] = m
                print(f"  {backend}: median {m['median']:.3f}s, min {m['min']:.3f}s, output: {m.get('output', '<missing/inconsistent>')}")
            except Exception as e:
                print(f"  {backend}: FAILED: {e}")

        # Cross-backend validation
        outputs = {b: v.get("output") for b, v in bench_results.items() if "output" in v}
        if not outputs:
            print(f"  [WARN] No successful backend outputs for {bench}")
        else:
            unique_outs = set(outputs.values())
            if len(unique_outs) == 1 and list(unique_outs)[0] == ref_out:
                print(f"  [OK] All backends agree on output: {ref_out}")
            else:
                print(f"  [MISMATCH] Backend outputs differ or disagree with reference: {outputs} (ref: {ref_out})")

        results[bench] = bench_results

    with open(args.json, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nWrote results to {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())