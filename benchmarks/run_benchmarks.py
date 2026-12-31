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
STDLIB_BENCHMARKS = ["xxhash64", "lz4", "chacha20", "aho_corasick", "radix_sort"]
STDLIB_MODULES = ["xxhash", "lz4", "chacha20", "aho_corasick", "radix_sort"]
REPO = ROOT.parent


# --- stdlib micro-benchmarks (benchmark-ingest bounty) ---------------------
# `import xxhash` etc. do not resolve to stdlib/*.ltl in the current
# toolchain, so the harness drops the five modules into one combined
# source file: every top-level name is prefixed with its module name
# (xxhash_hash64, lz4_compress, ... -- the names tests/stdlib_spiral_*
# already use), `pub` is stripped, and a small preamble supplies the
# bytes_of/char_at helpers the modules assume. One main() per benchmark
# is appended; inputs and expected outputs match reference/bench.py
# and reference/bench.js exactly (sizes are MiB).
#
# Append normalization: `x = x + [v]` is rewritten to `x += [v]`.
# The former copies the whole list on every append in the Python
# backend, which makes the specified MiB-scale workloads quadratic
# (a 1 MiB chacha20 output would copy ~500 G elements); `+=` extends
# in place. Algorithm and outputs are unchanged -- only the list
# growth strategy differs. This is the one deliberate deviation from
# the stdlib sources as written, and results should be read with it
# in mind.

_STDLIB_PREAMBLE = """\
fn char_at(s: str, i: int) -> str { return s[i] }
fn bytes_of(s: str) -> list {
    let xs = []
    let i = 0
    while i < len(s) { xs += [ord(s[i])]; i = i + 1 }
    return xs
}
fn bench_data(n: int) -> list {
    let pat = "the quick brown fox jumps over the lazy dog 0123456789; "
    let reps = idiv(n, 56) + 1
    return bytes_of(slice(pat * reps, 0, n))
}
fn bench_checksum(xs: list) -> int {
    let total = 0
    let i = 0
    while i < len(xs) { total += xs[i]; i = i + 1 }
    return total
}
"""

_STDLIB_MAINS = {
    "xxhash64": """
fn main() {
    let buf = bench_data(2 * 1024 * 1024)
    println(xxhash_hash64(buf, 0))
}
main()
""",
    "lz4": """
fn main() {
    let src = bench_data(4 * 1024 * 1024)
    let packed = lz4_compress(src)
    let back = lz4_decompress(packed)
    let ok = 0
    if len(back) == len(src) {
        ok = 1
        let i = 0
        while i < len(src) {
            if back[i] != src[i] { ok = 0 }
            i = i + 1
        }
    }
    println(str(len(packed)) + ":" + str(ok) + ":" + str(bench_checksum(back)))
}
main()
""",
    "chacha20": """
fn main() {
    let key = bytes_of("0123456789abcdef0123456789abcdef")
    let nonce = bytes_of("12345678abcd")
    let data = bench_data(1024 * 1024)
    let ct = chacha20_xor(key, nonce, 1, data)
    println(str(bench_checksum(ct)) + ":" + str(ct[0]) + ":" + str(ct[len(ct) - 1]))
}
main()
""",
    "aho_corasick": """
fn main() {
    let patterns = []
    let i = 0
    while i < 1000 {
        patterns += ["pat" + pad_left(str(i), 4, "0")]
        i = i + 1
    }
    let unit = "alpha beta gamma pat0042 delta pat0999 epsilon zeta; "
    let text = slice(unit * (idiv(1024 * 1024, 54) + 1), 0, 1024 * 1024)
    let auto = aho_corasick_build(patterns)
    let hits = aho_corasick_find_all(auto, text)
    let pid_sum = 0
    let end_sum = 0
    let j = 0
    while j < len(hits) {
        pid_sum += hits[j][0]
        end_sum += hits[j][1]
        j = j + 1
    }
    println(str(len(hits)) + ":" + str(pid_sum) + ":" + str(end_sum))
}
main()
""",
    "radix_sort": """
fn main() {
    let xs = []
    let x = 0x12345678
    let i = 0
    while i < 100000 {
        x = x ^ ((x << 13) & 0xFFFFFFFF)
        x = x ^ (x >> 17)
        x = x ^ ((x << 5) & 0xFFFFFFFF)
        x = x & 0xFFFFFFFF
        xs += [x]
        i = i + 1
    }
    let sorted = radix_sort_radix_sort_u32(xs)
    let weighted = 0
    let j = 0
    while j < len(sorted) {
        weighted = (weighted + (j + 1) * sorted[j]) % 1000000007
        j = j + 1
    }
    println(str(sorted[0]) + ":" + str(sorted[50000]) + ":"
            + str(sorted[len(sorted) - 1]) + ":" + str(weighted))
}
main()
""",
}


def build_stdlib_combined(bench: str) -> Path:
    """Generate build/stdlib_<bench>.ltl: all five stdlib modules in one
    combined source file (prefixed names) plus this bench's main()."""
    BUILD.mkdir(parents=True, exist_ok=True)
    parts = [_STDLIB_PREAMBLE]
    for mod in STDLIB_MODULES:
        src = (REPO / "stdlib" / f"{mod}.ltl").read_text()
        names = [a or b for a, b in
                 re.findall(r"^(?:pub )?fn (\w+)|^let (\w+)", src, re.M)]
        for name in sorted(names, key=len, reverse=True):
            src = re.sub(rf"\b{re.escape(name)}\b", f"{mod}_{name}", src)
        src = re.sub(r"^pub fn ", "fn ", src, flags=re.M)
        # Append normalization (see note above), including the
        # single-line `while ... { out = out + [x]; ... }` forms.
        src = re.sub(
            r"\b([A-Za-z_]\w*(?:\[[^\]]+\])?)\s*=\s*\1\s*\+\s*",
            r"\1 += ", src)
        lines = src.splitlines()
        parts.append(f"// ---- stdlib/{mod}.ltl (combined) ----\n"
                     + "\n".join(lines))
    parts.append(_STDLIB_MAINS[bench])
    out = BUILD / f"stdlib_{bench}.ltl"
    out.write_text("\n".join(parts))
    return out


def time_cmd(cmd: list[str], *, timeout: float = 600.0,
             env: dict | None = None) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, env=env)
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


def measure(cmd: list[str], *, warmup: int, iters: int,
            env: dict | None = None) -> dict:
    # Warmup
    for _ in range(warmup):
        time_cmd(cmd, env=env)
    # Measured
    samples = []
    output = ""
    for _ in range(iters):
        t, out = time_cmd(cmd, env=env)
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
    ap.add_argument("--json", default=None)
    ap.add_argument("--stdlib", action="store_true",
                    help="run the five stdlib micro-benchmarks "
                         "(xxhash64/lz4/chacha20/aho_corasick/radix_sort) "
                         "and write results/stdlib_results.md")
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.filter:
        selected = args.filter.split(",")
    elif args.stdlib:
        selected = STDLIB_BENCHMARKS
    else:
        selected = BENCHMARKS
    stdlib_mode = bool(selected) and all(b in STDLIB_BENCHMARKS
                                         for b in selected)
    if args.json is None:
        args.json = str(RESULTS / ("stdlib_results.json" if stdlib_mode
                                   else "results.json"))
    backends = args.backends.split(",")

    # Sanity
    if "node" in backends and not have("node"):
        print("skipping node (not installed)")
        backends.remove("node")
    if stdlib_mode and "lateralus-c99" in backends:
        print("skipping lateralus-c99 (C99 backend does not cover "
              "the stdlib modules)")
        backends.remove("lateralus-c99")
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
            env = None
            if b == "lateralus":
                src = (build_stdlib_combined(bench)
                       if bench in STDLIB_BENCHMARKS
                       else SRC / f"{bench}.ltl")
                cmd = [sys.executable, "-m", "lateralus_lang", "run", str(src)]
                # Run from a bare checkout without installing the package.
                env = {**os.environ,
                       "PYTHONPATH": str(REPO) + os.pathsep
                       + os.environ.get("PYTHONPATH", "")}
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
                r = measure(cmd, warmup=args.warmup, iters=args.iters, env=env)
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
    title = ("# Lateralus Stdlib Benchmark Results\n" if stdlib_mode
             else "# Lateralus Benchmark Results\n")
    md_lines = [title]
    if stdlib_mode:
        md_lines.append(
            "Five stdlib micro-benchmarks (benchmark-ingest bounty): "
            "xxhash64 over 2 MiB, lz4 compress+decompress round-trip of "
            "4 MiB, chacha20 encrypt 1 MiB, aho_corasick search of 1,000 "
            "patterns in 1 MiB, radix_sort_u32 on 100,000 keys. The "
            "Lateralus column runs stdlib/xxhash.ltl, lz4.ltl, "
            "chacha20.ltl, aho_corasick.ltl and radix_sort.ltl dropped "
            "into one combined source file (module-prefixed names); "
            "Python/Node are the matching references in "
            "benchmarks/reference/ on identical inputs. Outputs are "
            "checksums and must match across backends.\n")
        md_lines.append(
            "Note: in the combined source, `x = x + [v]` appends are "
            "normalized to `x += [v]` (in-place extend). The copying "
            "form is quadratic in the Python backend and cannot finish "
            "MiB-scale workloads; algorithm and outputs are unchanged.\n")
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
    md_path = RESULTS / ("stdlib_results.md" if stdlib_mode else "results.md")
    md_path.write_text("\n".join(md_lines) + "\n")
    print(f"\nWrote {args.json} and {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
