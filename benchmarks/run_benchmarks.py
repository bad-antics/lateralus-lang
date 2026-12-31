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
    ap.add_argument("--stdlib", action="store_true",
                    help="run the five stdlib micro-benchmarks instead")
    ap.add_argument("--scale", type=int, default=1,
                    help="stdlib only: divide bounty sizes by this (256 = smoke)")
    args = ap.parse_args()
    if args.stdlib:
        selected = args.filter.split(",") if args.filter else STDLIB_BENCHMARKS
        run_stdlib_benchmarks(iters=args.iters, warmup=args.warmup,
                              scale=args.scale, selected=selected)
        return 0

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




# ---------------------------------------------------------------------------
# Stdlib micro-benchmarks ([bounty] benchmark-ingest)
#
# `import xxhash` / `import lz4` / ... do not resolve in the current
# toolchain: the transpiler emits a Python `import` and the run dies with
# ModuleNotFoundError. So the harness builds a COMBINED source file per
# benchmark: shims for builtins the stdlib assumes but the preamble does
# not provide (char_at, bytes_of), then the stdlib module sources with
# private helpers renamed per module (read_u32_le exists in both
# xxhash.ltl and chacha20.ltl), then benchmarks/src/stdlib_suite.ltl
# with BENCH / SIZE substituted.
#
# Default sizes are the bounty sizes. The tree-walking interpreter has a
# hard 60 s per-run timeout and stdlib list building is `out = out + [x]`
# (quadratic), so at bounty sizes the Lateralus backend currently times
# out on lz4/chacha20; the harness records that honestly instead of
# faking a number, and --scale 256 runs a smoke size where all three
# backends finish and outputs are verified byte-identical.
# ---------------------------------------------------------------------------
import re

STDLIB_BENCHMARKS = ["xxhash", "lz4", "chacha20", "aho_corasick", "radix_sort"]
STDLIB_SIZES = {
    "xxhash": 2 * 1024 * 1024,        # xxhash64 over 2 MB
    "lz4": 4 * 1024 * 1024,           # lz4 round-trip of 4 MB
    "chacha20": 1 * 1024 * 1024,      # chacha20 encrypt 1 MB
    "aho_corasick": 1 * 1024 * 1024,  # 1,000 patterns in 1 MB of text
    "radix_sort": 100000,             # radix_sort_u32 on 100,000 keys
}
STDLIB_MODULES = ["xxhash", "lz4", "chacha20", "aho_corasick", "radix_sort"]
STDLIB_DIR = ROOT.parent / "stdlib"

# Per-module renames so the combined source has no name collisions.
STDLIB_RENAMES = {
    "xxhash": {
        "hash64_str": "xxhash_hash64_str", "hash64": "xxhash_hash64",
        "fnv1a_64_str": "xxhash_fnv1a_64_str", "fnv1a_64": "xxhash_fnv1a_64",
        "read_u64_le": "xx_read_u64_le", "read_u32_le": "xx_read_u32_le",
        "merge_round": "xx_merge_round", "round64": "xx_round64",
        "rotl64": "xx_rotl64", "u64": "xx_u64",
    },
    "lz4": {
        "compress": "lz4_compress", "decompress": "lz4_decompress",
        "emit_var_len": "lz4_emit_var_len", "hash4": "lz4_hash4",
    },
    "chacha20": {
        "quarter_round": "cc_quarter_round", "read_u32_le": "cc_read_u32_le",
        "u32_to_le": "cc_u32_to_le", "rotl32": "cc_rotl32",
        "block": "chacha20_block", "xor": "chacha20_xor", "u32": "cc_u32",
    },
    "aho_corasick": {
        "find_all_starts": "aho_find_all_starts", "find_all": "aho_find_all",
        "contains_any": "aho_contains_any", "ac_new_node": "aho_new_node",
        "build": "aho_build",
    },
    "radix_sort": {
        "counting_sort": "radix_counting_sort", "radix_pass": "radix_pass_impl",
        "str_char_at": "radix_str_char_at", "msd_sort": "radix_msd_sort",
    },
}

STDLIB_SHIMS = """\
// Shims: builtins stdlib/*.ltl assume but the preamble does not provide.
fn char_at(s: str, i: int) -> str { return s[i] }
fn bytes_of(s: str) -> list {
    let out = []
    let i = 0
    while i < len(s) { out = out + [ord(s[i])]; i = i + 1 }
    return out
}
"""


def combined_stdlib_source(bench: str, size: int) -> str:
    """Assemble shims + renamed stdlib modules + suite for one benchmark."""
    parts = [STDLIB_SHIMS]
    for mod in STDLIB_MODULES:
        src = (STDLIB_DIR / f"{mod}.ltl").read_text()
        src = re.sub(r"^pub fn ", "fn ", src, flags=re.MULTILINE)
        for old, new in STDLIB_RENAMES[mod].items():
            src = re.sub(rf"\b{re.escape(old)}\b", new, src)
        parts.append(f"// ---- stdlib/{mod}.ltl (combined) ----\n{src}")
    suite = (SRC / "stdlib_suite.ltl").read_text()
    suite = re.sub(r'let BENCH = "[^"]*"', f'let BENCH = "{bench}"', suite)
    suite = re.sub(r"let SIZE = \d+", f"let SIZE = {size}", suite)
    parts.append(suite)
    return "\n".join(parts)


def run_stdlib_benchmarks(*, iters: int, warmup: int, scale: int,
                          selected: list[str]) -> dict:
    """Run the five stdlib benchmarks on Lateralus / Python / Node.

    Outputs must be byte-identical across backends that finish; a
    backend that times out or errors is recorded as such.
    """
    BUILD.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    results: dict = {"scale": scale, "benchmarks": {}}
    for bench in selected:
        size = max(1024, STDLIB_SIZES[bench] // scale) if bench != "radix_sort" \
            else max(1000, STDLIB_SIZES[bench] // scale)
        combined = BUILD / f"stdlib_{bench}.ltl"
        combined.write_text(combined_stdlib_source(bench, size))
        cmds = {
            "lateralus": [sys.executable, "-m", "lateralus_lang", "run", str(combined)],
            "python": [sys.executable, str(REF / "stdlib_bench.py"), bench, str(size)],
        }
        if have("node"):
            cmds["node"] = ["node", str(REF / "stdlib_bench.js"), bench, str(size)]
        print(f"\n=== stdlib {bench} (size={size}) ===")
        entry: dict = {"size": size}
        for backend, cmd in cmds.items():
            try:
                r = measure(cmd, warmup=warmup, iters=iters)
                print(f"  {backend:14s} min={r['min']:.4f}s median={r['median']:.4f}s  out={r['output'][:60]}")
                entry[backend] = r
            except Exception as e:
                msg = str(e).splitlines()[0][:120] if str(e) else "failed"
                print(f"  {backend:14s} FAILED: {msg}")
                entry[backend] = {"error": msg}
        outs = {b: v["output"] for b, v in entry.items()
                if isinstance(v, dict) and "output" in v}
        entry["outputs_match"] = len(set(outs.values())) <= 1
        print(f"  correctness: {'OK' if entry['outputs_match'] else 'MISMATCH'} {outs}")
        results["benchmarks"][bench] = entry

    md = ["# Lateralus Stdlib Benchmark Results\n",
          f"Scale: 1/{scale} of bounty sizes · Python {sys.version.split()[0]}"
          f" · {iters} iters + {warmup} warmup · median wall time (s)\n",
          "| Benchmark | Size | Lateralus interp (s) | Python (s) | Node (s) | Output |",
          "|-----------|------|----------------------|------------|----------|--------|"]
    for bench, entry in results["benchmarks"].items():
        def cell(b):
            v = entry.get(b, {})
            return f"{v['median']:.4f}" if "median" in v else "— (see note)"
        out = next((v["output"] for v in entry.values()
                    if isinstance(v, dict) and "output" in v), "")
        md.append(f"| {bench} | {entry['size']} | {cell('lateralus')} | "
                  f"{cell('python')} | {cell('node')} | `{out}` |")
    md += ["",
           "Bounty sizes: xxhash 2 MiB, lz4 4 MiB round-trip, chacha20 1 MiB,",
           "aho_corasick 1,000 patterns in 1 MiB, radix_sort_u32 100,000 keys.",
           "Inputs are deterministic (4096-byte LCG chunk repeated) and identical",
           "across backends; outputs above are byte-identical where a backend",
           "finished. The interpreter's hard 60 s timeout plus quadratic",
           "`out = out + [x]` list building in stdlib lz4/chacha20 mean the",
           "Lateralus backend does not finish those two at full bounty size",
           "today; run with `--scale 256` for the smoke table and `--scale 1`",
           "to reproduce the timeouts. Python/Node finish full size."]
    (RESULTS / "stdlib_results.md").write_text("\n".join(md) + "\n")
    (RESULTS / "stdlib_results.json").write_text(json.dumps(results, indent=2))
    print(f"\nWrote {RESULTS / 'stdlib_results.md'} and stdlib_results.json")
    return results


if __name__ == "__main__":
    sys.exit(main())
