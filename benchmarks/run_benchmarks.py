#!/usr/bin/env python3
"""Cross-language benchmark harness for Lateralus vs Python vs Node.js.

Runs each benchmark N times per backend, reports median + min wall time,
writes results.json plus a Markdown table.
"""
from __future__ import annotations

import argparse
import json
import os
import re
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

STDLIB = ROOT.parent / "stdlib"
STDLIB_BENCHMARKS = [
    "stdlib_xxhash",
    "stdlib_lz4",
    "stdlib_chacha20",
    "stdlib_aho_corasick",
    "stdlib_radix_sort",
]


def combine_source(bench: str) -> Path:
    """Inline `import <stdlib-module>` lines of a benchmark source with the
    module sources from stdlib/, producing one combined .ltl file.

    The Python codegen cannot resolve stdlib imports (it emits a Python
    `import`, which fails), and the C99 backend consumes a single file, so
    stdlib benchmarks are always run from the combined source.
    """
    BUILD.mkdir(parents=True, exist_ok=True)
    out = BUILD / f"{bench}.combined.ltl"
    lines: list[str] = []
    for line in (SRC / f"{bench}.ltl").read_text().splitlines():
        m = re.match(r"^import ([a-z_0-9]+)$", line.strip())
        mod = STDLIB / f"{m.group(1)}.ltl" if m else None
        if mod is not None and mod.exists():
            lines.append(f"// ---- begin inlined stdlib/{m.group(1)}.ltl ----")
            lines.append(mod.read_text())
            lines.append(f"// ---- end inlined stdlib/{m.group(1)}.ltl ----")
        else:
            lines.append(line)
    out.write_text("\n".join(lines) + "\n")
    return out


def build_c99_combined(bench: str, combined: Path) -> Path:
    """Transpile a combined stdlib source .ltl -> .c and compile with gcc -O2."""
    BUILD.mkdir(parents=True, exist_ok=True)
    c_out = BUILD / f"{bench}.c"
    bin_out = BUILD / f"{bench}_c99"
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(combined), "-o", str(c_out)],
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


def run_stdlib(args) -> int:
    """Run the stdlib micro-benchmark suite (BOUNTIES.md: benchmark-ingest).

    Each benchmark's Lateralus source is combined with the stdlib modules it
    imports (see combine_source), then run on the Lateralus interpreter and
    attempted on the C99 backend, alongside the pure-Python and pure-Node
    reference implementations in reference/stdlib_bench.{py,js}. All backends
    generate identical inputs and must produce identical output; mismatches
    and backend failures are recorded, not hidden. Results go to
    results/stdlib_results.{json,md}.
    """
    RESULTS.mkdir(parents=True, exist_ok=True)
    # The interpreter backend transpiles to Python and execs a temp file, so
    # it needs the in-repo lateralus_lang package importable even when the
    # project has not been pip-installed into the environment.
    repo_root = str(ROOT.parent)
    pp = os.environ.get("PYTHONPATH", "")
    if repo_root not in pp.split(os.pathsep):
        os.environ["PYTHONPATH"] = repo_root + (os.pathsep + pp if pp else "")
    selected = args.filter.split(",") if args.filter else STDLIB_BENCHMARKS
    backends = args.backends.split(",")

    if "node" in backends and not have("node"):
        print("skipping node (not installed)")
        backends.remove("node")
    if "lateralus-c99" in backends and not have("gcc"):
        print("skipping lateralus-c99 (gcc not installed)")
        backends.remove("lateralus-c99")

    print("\n=== Combining stdlib sources ===")
    combined: dict[str, Path] = {}
    for bench in selected:
        combined[bench] = combine_source(bench)
        print(f"  {bench:22s} -> {combined[bench].name}")

    c99_bins: dict[str, Path] = {}
    if "lateralus-c99" in backends:
        print("\n=== Building C99 binaries (combined sources) ===")
        for bench in selected:
            try:
                c99_bins[bench] = build_c99_combined(bench, combined[bench])
                print(f"  {bench:22s} built {c99_bins[bench].name}")
            except Exception as e:
                print(f"  {bench:22s} SKIP: {str(e).splitlines()[0][:80]}")

    results: dict = {
        "meta": {
            "python": sys.version.split()[0],
            "node": subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip() if have("node") else None,
            "iters": args.iters,
            "warmup": args.warmup,
            "suite": "stdlib",
        },
        "benchmarks": {},
    }

    for bench in selected:
        print(f"\n=== {bench} ===")
        results["benchmarks"][bench] = {}
        for b in backends:
            if b == "lateralus":
                cmd = [sys.executable, "-m", "lateralus_lang", "run", str(combined[bench])]
            elif b == "lateralus-c99":
                if bench not in c99_bins:
                    print(f"  {b:14s} skipped (C99 build failed)")
                    results["benchmarks"][bench][b] = {"error": "C99 build failed"}
                    continue
                cmd = [str(c99_bins[bench])]
            elif b == "python":
                cmd = [sys.executable, str(REF / "stdlib_bench.py"), bench]
            elif b == "node":
                cmd = ["node", str(REF / "stdlib_bench.js"), bench]
            else:
                continue
            try:
                r = measure(cmd, warmup=args.warmup, iters=args.iters)
                if not r["output"]:
                    # Every benchmark prints a result. An empty stdout means
                    # the run died silently — the Lateralus interpreter
                    # reports its 60 s cap on stderr with exit code 0.
                    raise RuntimeError("empty output (interpreter timeout or silent failure)")
                print(f"  {b:14s} min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                results["benchmarks"][bench][b] = r
            except Exception as e:
                print(f"  {b:14s} FAILED: {str(e).splitlines()[0][:80]}")
                results["benchmarks"][bench][b] = {"error": str(e)}

    print("\n=== Correctness ===")
    for bench, backs in results["benchmarks"].items():
        outs = {b: v.get("output") for b, v in backs.items() if "output" in v}
        unique = set(outs.values())
        status = "OK" if len(unique) == 1 and outs else "MISMATCH"
        print(f"  {bench:22s} {status}  {outs}")

    md_lines = ["# Lateralus Stdlib Benchmark Results\n"]
    md_lines.append(f"Python {results['meta']['python']} · Node {results['meta']['node']} · gcc -O2 · {args.iters} iters + {args.warmup} warmup\n")
    md_lines.append("Inputs are generated deterministically (same generator in all three")
    md_lines.append("implementations); every backend must print identical output.\n")
    md_lines.append("| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |")
    md_lines.append("|-----------|-------------------|----------------------|------------|----------|--------|")
    for bench, backs in results["benchmarks"].items():
        def cell(b):
            v = backs.get(b, {})
            if "error" in v or "median" not in v:
                return "—"
            return f"{v['median']:.4f}"
        out = next((v.get("output", "") for v in backs.values() if "output" in v), "")
        out = out.replace("\n", " / ")
        md_lines.append(
            f"| {bench} | {cell('lateralus-c99')} | {cell('lateralus')} | "
            f"{cell('python')} | {cell('node')} | `{out}` |"
        )
    md_lines.append("")
    md_lines.append("Notes:")
    md_lines.append("- The Lateralus interpreter backend (`lateralus_lang run`) enforces a")
    md_lines.append("  60 s per-run cap. `stdlib_lz4` (4 MB) and `stdlib_chacha20` (1 MB)")
    md_lines.append("  exceed it: both stdlib modules build output with per-element list")
    md_lines.append("  concatenation (`out = out + [x]`), which is O(n^2) under the Python")
    md_lines.append("  codegen. Their rows record the timeout; the Python and Node")
    md_lines.append("  references complete and cross-check each other.")
    md_lines.append("- The C99 backend does not yet compile the stdlib sources (the codegen")
    md_lines.append("  emits prototypes using the untranslated `list` type), so the C99")
    md_lines.append("  column records the build failure until the codegen learns the")
    md_lines.append("  stdlib type annotations.")
    md_lines.append("- `stdlib_aho_corasick`'s benchmark source shims `char_at()` (an")
    md_lines.append("  interpreter builtin the Python codegen does not provide) so the")
    md_lines.append("  module runs unchanged.")

    json_path = RESULTS / "stdlib_results.json"
    json_path.write_text(json.dumps(results, indent=2))
    (RESULTS / "stdlib_results.md").write_text("\n".join(md_lines) + "\n")
    print(f"\nWrote {json_path} and {RESULTS / 'stdlib_results.md'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--filter", default=None, help="comma-separated bench names")
    ap.add_argument("--backends", default="lateralus,lateralus-c99,python,node")
    ap.add_argument("--json", default=str(RESULTS / "results.json"))
    ap.add_argument("--stdlib", action="store_true",
                    help="run the stdlib micro-benchmark suite instead of the classic suite")
    args = ap.parse_args()

    if args.stdlib:
        return run_stdlib(args)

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
