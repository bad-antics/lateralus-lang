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

STDLIB_BENCHMARKS = [
    "xxhash64_2mb",
    "lz4_roundtrip_4mb",
    "chacha20_1mb",
    "aho_corasick_1mb",
    "radix_sort_u32_100k",
]

BENCHMARKS = ["fib", "sieve", "mandelbrot", "binary_trees", "nbody"] + STDLIB_BENCHMARKS

# Shared input contract for the stdlib set (see benchmarks/src/*.ltl headers):
# xorshift64 PRNG (Marsaglia, full 64-bit state, masked every step); data byte
# p = low 8 bits of the (p+1)-th step output; per-bench seeds documented in
# the .ltl headers; all digests are FNV-1a 64 folded over the emitted bytes.
INPUT_CONTRACT = (
    "xorshift64 PRNG (Marsaglia, 64-bit state, masked); byte p = low 8 bits "
    "of step p+1; per-bench seeds in benchmarks/src/*.ltl headers; digests = "
    "FNV-1a 64 (basis 0xCBF29CE484222325, prime 0x100000001B3)"
)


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

    # Sanity
    if "node" in backends and not have("node"):
        print("skipping node (not installed)")
        backends.remove("node")
    if "lateralus-c99" in backends and not have("gcc"):
        print("skipping lateralus-c99 (gcc not installed)")
        backends.remove("lateralus-c99")

    # Pre-build C99 binaries so compile time doesn't pollute runtime samples.
    c99_bins: dict[str, Path] = {}
    if "lateralus-c99" in backends:
        print("\n=== Building C99 binaries ===")
        for bench in selected:
            try:
                c99_bins[bench] = build_c99(bench)
                print(f"  {bench:14s} built {c99_bins[bench].name}")
            except Exception as e:
                print(f"  {bench:14s} SKIP: {str(e).splitlines()[0][:80]}")

    results: dict = {
        "meta": {
            "python": sys.version.split()[0],
            "node": subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip() if have("node") else None,
            "gcc": (subprocess.run(["gcc", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
                    if have("gcc") else None),
            "iters": args.iters,
            "warmup": args.warmup,
        },
        "benchmarks": {},
    }

    for bench in selected:
        print(f"\n=== {bench} ===")
        results["benchmarks"][bench] = {}
        for b in backends:
            if b == "lateralus":
                cmd = [sys.executable, "-m", "lateralus_lang", "run", str(SRC / f"{bench}.ltl")]
            elif b == "lateralus-c99":
                if bench not in c99_bins:
                    print(f"  {b:14s} skipped (C99 build failed)")
                    results["benchmarks"][bench][b] = {"error": "C99 build failed"}
                    continue
                cmd = [str(c99_bins[bench])]
            elif b == "python":
                cmd = [sys.executable, str(REF / "bench.py"), bench]
            elif b == "node":
                cmd = ["node", str(REF / "bench.js"), bench]
            else:
                continue
            try:
                r = measure(cmd, warmup=args.warmup, iters=args.iters)
                print(f"  {b:14s} min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                results["benchmarks"][bench][b] = r
            except Exception as e:
                print(f"  {b:14s} FAILED: {str(e).splitlines()[0][:80]}")
                results["benchmarks"][bench][b] = {"error": str(e)}

    # Cross-check outputs match
    print("\n=== Correctness ===")
    for bench, backs in results["benchmarks"].items():
        outs = {b: v.get("output") for b, v in backs.items() if "output" in v}
        unique = set(outs.values())
        status = "OK" if len(unique) == 1 else "MISMATCH"
        print(f"  {bench:14s} {status}  {outs}")

    # Markdown table
    md_lines = ["# Lateralus Benchmark Results\n"]
    md_lines.append(f"Python {results['meta']['python']} · Node {results['meta']['node']} · gcc -O2 · {args.iters} iters + {args.warmup} warmup\n")
    md_lines.append("| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |")
    md_lines.append("|-----------|-------------------|----------------------|------------|----------|--------|")
    for bench, backs in results["benchmarks"].items():
        def cell(b):
            v = backs.get(b, {})
            if "error" in v or "median" not in v:
                return "—"
            return f"{v['median']:.4f}"
        out = next((v.get("output", "") for v in backs.values() if "output" in v), "")
        md_lines.append(
            f"| {bench} | {cell('lateralus-c99')} | {cell('lateralus')} | "
            f"{cell('python')} | {cell('node')} | `{out}` |"
        )

    Path(args.json).write_text(json.dumps(results, indent=2))
    (RESULTS / "results.md").write_text("\n".join(md_lines) + "\n")
    print(f"\nWrote {args.json} and {RESULTS / 'results.md'}")

    # ── stdlib set: dedicated results files ────────────────────────────────
    stdlib_sel = [b for b in selected if b in STDLIB_BENCHMARKS]
    if stdlib_sel:
        def cell(bk, v):
            if "error" in v or "median" not in v:
                return "—"
            return f"{v['median']:.4f}"

        corr: dict = {}
        for b in stdlib_sel:
            outs = {bk: vv.get("output") for bk, vv in results["benchmarks"][b].items()
                    if "output" in vv}
            backs = ", ".join(sorted(outs)) if outs else "none"
            corr[b] = ("OK" if len(set(outs.values())) == 1 else "MISMATCH") + f" ({backs})"

        std_meta = dict(results["meta"])
        std_meta["input_contract"] = INPUT_CONTRACT
        std_results = {
            "meta": std_meta,
            "benchmarks": {b: results["benchmarks"][b] for b in stdlib_sel},
            "correctness": corr,
        }
        (RESULTS / "stdlib_results.json").write_text(json.dumps(std_results, indent=2))

        smd = ["# Lateralus Stdlib Benchmark Results\n"]
        smd.append(
            f"Python {std_meta['python']} · Node {std_meta['node']} · "
            f"{std_meta['gcc'] or 'gcc ?'} · {args.iters} iters + {args.warmup} warmup\n"
        )
        smd.append(f"Inputs: {INPUT_CONTRACT}\n")
        smd.append("| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |")
        smd.append("|-----------|-------------------|----------------------|------------|----------|--------|")
        for b in stdlib_sel:
            backs = results["benchmarks"][b]
            out = next((v.get("output", "") for v in backs.values() if "output" in v), "")
            smd.append(
                f"| {b} | {cell('lateralus-c99', backs.get('lateralus-c99', {}))} | "
                f"{cell('lateralus', backs.get('lateralus', {}))} | "
                f"{cell('python', backs.get('python', {}))} | "
                f"{cell('node', backs.get('node', {}))} | `{out}` |"
            )
        smd.append("\n## Per-backend min / median (s)\n")
        smd.append("| Benchmark | Backend | min | median |")
        smd.append("|-----------|---------|-----|--------|")
        for b in stdlib_sel:
            for bk in ("lateralus-c99", "lateralus", "python", "node"):
                v = results["benchmarks"][b].get(bk, {})
                if "median" in v:
                    smd.append(f"| {b} | {bk} | {v['min']:.4f} | {v['median']:.4f} |")
                else:
                    smd.append(f"| {b} | {bk} | — | — (skip: {str(v.get('error', ''))[:60]}) |")
        smd.append("\n## Correctness (all backends' stdout byte-identical)\n")
        for b in stdlib_sel:
            smd.append(f"- {b}: {corr[b]}")
        (RESULTS / "stdlib_results.md").write_text("\n".join(smd) + "\n")
        print(f"Wrote {RESULTS / 'stdlib_results.md'} and {RESULTS / 'stdlib_results.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
