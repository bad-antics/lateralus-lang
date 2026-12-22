#!/usr/bin/env python3
"""Cross-language benchmark harness for Lateralus vs Python vs Node.js.

Runs each benchmark N times per backend, reports median + min wall time,
writes results.json plus a Markdown table (benchmarks/results/stdlib_results.md).

For Lateralus backends, stdlib imports (import xxhash, import lz4, import
chacha20, import aho_corasick, import algorithms) are resolved from
stdlib/*.ltl and inlined into a combined temporary .ltl file before
transpilation/execution — exactly as the benchmark-ingest bounty requires.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
SRC = ROOT / "src"
REF = ROOT / "reference"
RESULTS = ROOT / "results"
STDLIB = REPO_ROOT / "stdlib"
BUILD = ROOT / "build"
LTLCC = REPO_ROOT / "bin" / "ltlc"

BENCHMARKS = [
    "fib", "sieve", "mandelbrot", "binary_trees", "nbody",
    "bench_xxhash64", "bench_lz4", "bench_chacha20",
    "bench_aho_corasick", "bench_radix_sort_u32",
]

# Mapping of new benchmarks to the stdlib modules they import (for inline).
STDLIB_IMPORTS: dict[str, list[str]] = {
    "bench_xxhash64": ["xxhash"],
    "bench_lz4": ["lz4"],
    "bench_chacha20": ["chacha20"],
    "bench_aho_corasick": ["aho_corasick"],
    "bench_radix_sort_u32": ["algorithms"],
}


def _find_imports(ltl_text: str) -> list[str]:
    """Extract module names from `import xxx` lines in an .ltl file."""
    mods: list[str] = []
    for line in ltl_text.splitlines():
        m = re.match(r"\s*import\s+([A-Za-z_][A-Za-z0-9_]*)", line)
        if m:
            mods.append(m.group(1))
    return mods


def _extract_all_fn_names(source: str) -> list[str]:
    """Extract all function names (fn and pub fn) from source."""
    names: list[str] = []
    for m in re.finditer(r"\b(?:pub\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source):
        names.append(m.group(1))
    return names


def _strip_problematic_fns(source: str) -> str:
    """Remove function definitions that use `type()` as a callable
    (a Lateralus keyword), which break the parser when inlined.
    Currently: flatten, unique in algorithms.ltl."""
    result = []
    i = 0
    while i < len(source):
        m = re.match(r"\s*fn\s+(flatten|unique)\s*\(", source[i:])
        if m:
            # Skip until next top-level 'fn ' or end of file
            j = i + m.end()
            depth = 0
            in_str = False
            esc = False
            while j < len(source):
                ch = source[j]
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"' and not in_str:
                    in_str = True
                elif ch == '"' and in_str:
                    in_str = False
                elif not in_str and ch == "{":
                    depth += 1
                elif not in_str and ch == "}":
                    depth -= 1
                    if depth == 0:
                        j += 1
                        break
                j += 1
            i = j
        else:
            result.append(source[i])
            i += 1
    return "".join(result)


def _resolve_inline(bench_name: str) -> str:
    """Read benchmark .ltl, inline the imported stdlib module(s)
    (minus type()-using helpers like flatten/unique), replace
    mod.func() with func() in the benchmark text, and return
    combined text ready for ltlc."""
    bench_path = SRC / f"{bench_name}.ltl"
    text = bench_path.read_text(encoding="utf-8")
    parts: list[str] = []
    for mod in _find_imports(text):
        stdlib_path = STDLIB / f"{mod}.ltl"
        if stdlib_path.exists():
            mod_text = _strip_problematic_fns(
                stdlib_path.read_text(encoding="utf-8"))
            parts.append(mod_text)
            # Replace mod.funcname -> funcname for every fn in the module
            for fn_name in _extract_all_fn_names(mod_text):
                text = text.replace(f"{mod}.{fn_name}", fn_name)
        else:
            print(f"[WARN] stdlib/{mod}.ltl not found for {bench_name}")
    parts.append(f"// ── benchmark {bench_name} ──")
    # Drop import lines (functions are inlined; prefixed calls already replaced)
    bench_lines = [l for l in text.splitlines()
                   if not re.match(r"\s*import\s+", l)]
    parts.append("\n".join(bench_lines))
    return "\n".join(parts)


def time_cmd(cmd: list[str], *, timeout: float = 300.0) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(
            f"{cmd!r} failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
        )
    return elapsed, proc.stdout.strip()


def transpile_and_run_ltl(combined_text: str, *, warmup: int, iters: int) -> dict:
    """Write combined .ltl to temp file, check + run via ltlc, measure wall time."""
    with tempfile.NamedTemporaryFile(suffix=".ltl", mode="w",
                                     delete=False, encoding="utf-8") as f:
        f.write(combined_text)
        tmp_path = f.name

    def run_once() -> tuple[float, str]:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, str(LTLCC), "run", tmp_path],
            capture_output=True, text=True, timeout=300,
        )
        elapsed = time.perf_counter() - t0
        if proc.returncode != 0:
            raise RuntimeError(
                f"ltlc run failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
            )
        return elapsed, proc.stdout.strip()

    # Warmup
    for _ in range(warmup):
        run_once()

    samples: list[float] = []
    output = ""
    for _ in range(iters):
        t, out = run_once()
        samples.append(t)
        output = out

    try:
        Path(tmp_path).unlink()
    except OSError:
        pass

    return {
        "min": min(samples),
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "samples": samples,
        "output": output,
    }


def measure_lateralus(bench_name: str, *, warmup: int, iters: int) -> dict:
    combined = _resolve_inline(bench_name)
    return transpile_and_run_ltl(combined, warmup=warmup, iters=iters)


def measure_lateralus_c99(bench_name: str, *, warmup: int, iters: int) -> dict:
    """Transpile combined .ltl -> C99, compile with gcc -O2, run binary."""
    combined = _resolve_inline(bench_name)
    BUILD.mkdir(parents=True, exist_ok=True)
    c_out = BUILD / f"{bench_name}.c"
    bin_out = BUILD / f"{bench_name}_c99"

    with tempfile.NamedTemporaryFile(suffix=".ltl", mode="w",
                                     delete=False, encoding="utf-8") as f:
        f.write(combined)
        tmp_ltl = f.name

    # Transpile .ltl -> .c
    proc = subprocess.run(
        [sys.executable, str(LTLCC), "c", tmp_ltl, "-o", str(c_out)],
        capture_output=True, text=True,
    )
    try:
        Path(tmp_ltl).unlink()
    except OSError:
        pass
    if proc.returncode != 0:
        return {"error": f"transpile failed: {proc.stderr.splitlines()[0] if proc.stderr else '?'}"}

    # Compile C99
    proc = subprocess.run(
        ["gcc", "-O2", "-o", str(bin_out), str(c_out), "-lm"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return {"error": f"gcc failed: {proc.stderr.splitlines()[0] if proc.stderr else '?'}"}

    def run_bin() -> tuple[float, str]:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [str(bin_out)], capture_output=True, text=True, timeout=300,
        )
        elapsed = time.perf_counter() - t0
        if proc.returncode != 0:
            raise RuntimeError(
                f"binary failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
            )
        return elapsed, proc.stdout.strip()

    for _ in range(warmup):
        run_bin()

    samples: list[float] = []
    output = ""
    for _ in range(iters):
        t, out = run_bin()
        samples.append(t)
        output = out

    return {
        "min": min(samples),
        "median": statistics.median(samples),
        "mean": statistics.mean(samples),
        "samples": samples,
        "output": output,
    }


def measure_ref(cmd: list[str], *, warmup: int, iters: int) -> dict:
    def run_once() -> tuple[float, str]:
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        elapsed = time.perf_counter() - t0
        if proc.returncode != 0:
            raise RuntimeError(
                f"{cmd!r} failed rc={proc.returncode}\nSTDERR:\n{proc.stderr}"
            )
        return elapsed, proc.stdout.strip()

    for _ in range(warmup):
        run_once()

    samples: list[float] = []
    output = ""
    for _ in range(iters):
        t, out = run_once()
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
    ap.add_argument("--json", default=str(RESULTS / "results.json"))
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    selected = args.filter.split(",") if args.filter else BENCHMARKS
    backends = args.backends.split(",")

    # Sanity: drop backends whose tools are missing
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

    for bench in selected:
        print(f"\n=== {bench} ===")
        results["benchmarks"][bench] = {}

        # lateralus (interpreter)
        if "lateralus" in backends:
            try:
                r = measure_lateralus(bench, warmup=args.warmup, iters=args.iters)
                print(f"  lateralus   min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                results["benchmarks"][bench]["lateralus"] = r
            except Exception as e:
                print(f"  lateralus   FAILED: {str(e).splitlines()[0][:80]}")
                results["benchmarks"][bench]["lateralus"] = {"error": str(e)}

        # lateralus-c99
        if "lateralus-c99" in backends:
            try:
                r = measure_lateralus_c99(bench, warmup=args.warmup, iters=args.iters)
                if "error" in r:
                    print(f"  lateralus-c99 FAILED: {r['error'][:80]}")
                else:
                    print(f"  lateralus-c99 min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                results["benchmarks"][bench]["lateralus-c99"] = r
            except Exception as e:
                print(f"  lateralus-c99 FAILED: {str(e).splitlines()[0][:80]}")
                results["benchmarks"][bench]["lateralus-c99"] = {"error": str(e)}

        # python reference
        if "python" in backends:
            ref = REF / "bench.py"
            if ref.exists():
                try:
                    r = measure_ref(
                        [sys.executable, str(ref), bench],
                        warmup=args.warmup, iters=args.iters,
                    )
                    print(f"  python      min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                    results["benchmarks"][bench]["python"] = r
                except Exception as e:
                    print(f"  python      FAILED: {str(e).splitlines()[0][:80]}")
                    results["benchmarks"][bench]["python"] = {"error": str(e)}
            else:
                print(f"  python      skipped (no {ref})")
                results["benchmarks"][bench]["python"] = {"error": "no reference"}

        # node reference
        if "node" in backends:
            ref = REF / "bench.js"
            if ref.exists():
                try:
                    r = measure_ref(
                        ["node", str(ref), bench],
                        warmup=args.warmup, iters=args.iters,
                    )
                    print(f"  node        min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:40]}")
                    results["benchmarks"][bench]["node"] = r
                except Exception as e:
                    print(f"  node        FAILED: {str(e).splitlines()[0][:80]}")
                    results["benchmarks"][bench]["node"] = {"error": str(e)}
            else:
                print(f"  node        skipped (no {ref})")
                results["benchmarks"][bench]["node"] = {"error": "no reference"}

    # Cross-check outputs match
    print("\n=== Correctness ===")
    for bench, backs in results["benchmarks"].items():
        outs = {b: v.get("output") for b, v in backs.items() if "output" in v}
        unique = set(outs.values())
        status = "OK" if len(unique) == 1 else "MISMATCH"
        print(f"  {bench:24s} {status}  {outs}")

    # Markdown table (stdlib_results.md)
    md_lines = ["# Lateralus Stdlib Benchmark Results\n"]
    md_lines.append(
        f"Python {results['meta']['python']} · "
        f"Node {results['meta']['node']} · "
        f"{args.iters} iters + {args.warmup} warmup\n"
    )
    md_lines.append(
        "| Benchmark | Lateralus interp (s) | Lateralus C99 (s) | Python (s) | Node (s) | Output |"
    )
    md_lines.append(
        "|-----------|----------------------|-------------------|------------|----------|--------|"
    )
    for bench, backs in results["benchmarks"].items():
        def cell(b):
            v = backs.get(b, {})
            if "error" in v or "median" not in v:
                return "—"
            return f"{v['median']:.4f}"
        out = next((v.get("output", "") for v in backs.values() if "output" in v), "")
        md_lines.append(
            f"| {bench} | {cell('lateralus')} | {cell('lateralus-c99')} | "
            f"{cell('python')} | {cell('node')} | `{out}` |"
        )

    results_path = RESULTS / "results.json"
    md_path = RESULTS / "stdlib_results.md"
    results_path.write_text(json.dumps(results, indent=2))
    md_path.write_text("\n".join(md_lines) + "\n")
    print(f"\nWrote {results_path} and {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
