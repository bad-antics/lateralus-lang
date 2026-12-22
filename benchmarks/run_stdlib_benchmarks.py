#!/usr/bin/env python3
"""Cross-language benchmark harness for the Lateralus stdlib micro-benchmarks.

Runs the five stdlib benchmarks (xxhash64 / lz4 / chacha20 / aho-corasick /
radix_sort) against three backends — the Lateralus tree-walking interpreter,
CPython and Node.js — and checks that all three produce byte-identical output
before recording timings.

The Lateralus side lives in `src/stdlib_suite.ltl`, which inlines the five
stdlib modules plus the two builtins they need (`bytes_of` / `char_at`).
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

# 与 src/stdlib_suite.ltl / reference/stdlib_bench.py / reference/stdlib_bench.js
# 三处保持一致;任何一处改动都必须同步另外两处,否则正确性校验会失败。
BENCHMARKS = ["xxhash", "lz4", "chacha20", "aho", "radix"]


def time_cmd(cmd: list[str], *, timeout: float = 300.0) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(
            f"{cmd!r} failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
        )
    return elapsed, proc.stdout.strip()


def build_c99(bench: str) -> Path:
    """Transpile .ltl → .c and compile with gcc -O2. Returns binary path."""
    BUILD.mkdir(parents=True, exist_ok=True)
    src = SRC / f"{bench}.ltl"
    c_out = BUILD / f"{bench}.c"
    bin_out = BUILD / f"{bench}_c99"
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(c_out)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"transpile failed: {proc.stderr}")
    proc = subprocess.run(
        ["gcc", "-O2", "-o", str(bin_out), str(c_out), "-lm"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gcc failed: {proc.stderr.splitlines()[0] if proc.stderr else '?'}")
    return bin_out


def measure(cmd: list[str], *, warmup: int, iters: int) -> dict:
    for _ in range(warmup):
        time_cmd(cmd)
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
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--filter", default=None, help="comma-separated bench names")
    ap.add_argument("--backends", default="lateralus,python,node")
    ap.add_argument("--json", default=str(RESULTS / "stdlib_results.json"))
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    selected = args.filter.split(",") if args.filter else BENCHMARKS
    backends = args.backends.split(",")

    if "node" in backends and not have("node"):
        print("skipping node (not installed)")
        backends.remove("node")
    if "lateralus-c99" in backends and not have("gcc"):
        print("skipping lateralus-c99 (gcc not installed)")
        backends.remove("lateralus-c99")

    results: dict = {
        "meta": {
            "python": sys.version.split()[0],
            "node": subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip() if have("node") else None,
            "iters": args.iters,
            "warmup": args.warmup,
        },
        "benchmarks": {},
    }

    # Lateralus 侧:五个 benchmark 在同一个 .ltl 里,只跑一次,再按行拆给各 benchmark。
    # 每个 benchmark 各跑一次要 ~27s,跑五次没有意义。
    lat_lines: dict[str, str] = {}
    lat_median = None
    if "lateralus" in backends:
        print("\n=== lateralus (whole suite, one run) ===")
        cmd = [sys.executable, "-m", "lateralus_lang", "run", str(SRC / "stdlib_suite.ltl")]
        try:
            r = measure(cmd, warmup=args.warmup, iters=args.iters)
            for line in r["output"].splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    lat_lines[k.strip()] = v.strip()
            lat_median = r["median"]
            print(f"  lateralus      min={r['min']:.4f}s median={r['median']:.4f}s  ({len(lat_lines)} outputs)")
        except Exception as e:
            print(f"  lateralus      FAILED: {str(e).splitlines()[0][:80]}")

    for bench in selected:
        print(f"\n=== {bench} ===")
        results["benchmarks"][bench] = {}
        for b in backends:
            if b == "lateralus":
                if bench not in lat_lines:
                    results["benchmarks"][bench][b] = {"error": "not in lateralus output"}
                    continue
                # 整套的耗时无法拆到单个 benchmark,这里只记它的输出。
                results["benchmarks"][bench][b] = {
                    "output": lat_lines[bench],
                    "median": None,
                    "note": "whole-suite time, not per-benchmark",
                }
                extra = f"(suite {lat_median:.4f}s)  " if lat_median else ""
                print(f"  {b:14s} {extra}out={lat_lines[bench][:60]}")
                continue
            elif b == "python":
                cmd = [sys.executable, str(REF / "stdlib_bench.py"), bench]
            elif b == "node":
                cmd = ["node", str(REF / "stdlib_bench.js"), bench]
            else:
                continue
            try:
                r = measure(cmd, warmup=args.warmup, iters=args.iters)
                print(f"  {b:14s} min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:60]}")
                results["benchmarks"][bench][b] = r
            except Exception as e:
                print(f"  {b:14s} FAILED: {str(e).splitlines()[0][:80]}")
                results["benchmarks"][bench][b] = {"error": str(e)}

    # Correctness: three backends must agree byte-for-byte.
    print("\n=== Correctness ===")
    all_ok = True
    for bench in selected:
        backs = results["benchmarks"][bench]
        outs = {}
        for b, v in backs.items():
            if "output" not in v:
                continue
            if b == "lateralus":
                outs[b] = lat_lines.get(bench, "")
            else:
                outs[b] = v["output"]
        unique = set(outs.values())
        status = "OK" if len(unique) == 1 else "MISMATCH"
        if len(unique) != 1:
            all_ok = False
        print(f"  {bench:14s} {status}  {outs}")

    # Markdown table
    md: list[str] = []
    md.append("# Lateralus stdlib benchmark results\n")
    md.append(
        f"Python {results['meta']['python']} · Node {results['meta']['node']} · "
        f"{args.iters} iters + {args.warmup} warmup · "
        f"correctness: {'all backends agree' if all_ok else 'MISMATCH'}\n"
    )
    md.append("| Benchmark | Lateralus output | CPython (s) | Node (s) | Shared output |")
    md.append("|-----------|------------------|-------------|-----------|---------------|")
    for bench in selected:
        backs = results["benchmarks"][bench]

        def cell(b: str) -> str:
            v = backs.get(b, {})
            if "error" in v or "median" not in v:
                return "—"
            return f"{v['median']:.4f}"

        out = next((v.get("output", "") for b, v in backs.items() if "output" in v and b != "lateralus"), "")
        lat_out = backs.get("lateralus", {}).get("output", "")
        md.append(
            f"| {bench} | `{lat_out}` | {cell('python')} | {cell('node')} | `{out}` |"
        )
    md.append("")
    md.append("## Notes\n")
    md.append(
        "- All three backends compute the same checksums over the same "
        "deterministic inputs, so the output column is identical by construction "
        "when the implementations agree.\n"
        "- The Lateralus column is the tree-walking interpreter "
        "(`lateralus run`), which pays a large fixed compile cost per run; "
        "that cost is included in the timing because the harness measures the "
        "whole subprocess.\n"
        "- The interpreter has a hard 60 s per-run timeout "
        "(`lateralus_lang/compiler.py`), so the input sizes here are sized to "
        "stay well inside it. Scaling up means using the C99 backend.\n"
    )

    Path(args.json).write_text(json.dumps(results, indent=2))
    (RESULTS / "stdlib_results.md").write_text("\n".join(md) + "\n")
    print(f"\nWrote {args.json} and {RESULTS / 'stdlib_results.md'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
