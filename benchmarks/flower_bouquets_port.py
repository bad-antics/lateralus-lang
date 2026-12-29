#!/usr/bin/env python3
"""Port check for examples/flower_bouquets.ltl: correctness and wall time.

The compiled port answers a strip of rows generated the same way the Python
reference reads them, and both are timed on one long row.

    python3 benchmarks/flower_bouquets_port.py
"""
from __future__ import annotations

import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "examples" / "flower_bouquets.ltl"
REFERENCE = ROOT / "examples" / "flower_bouquets_reference.py"
ROWS = 500
LONG_INPUT = 2_000_000
RUNS = 3


def build(calls: list[tuple[str, int]]) -> Path:
    body = PORT.read_text().split("fn main()")[0]
    lines = []
    for i, (row, k) in enumerate(calls):
        lines.append(f"    let row{i}: list = {row}")
        lines.append(f"    println(str(max_bouquets(row{i}, {k})))")
    program = body + "\nfn main() {\n" + "\n".join(lines) + "\n}\n"
    out = Path(tempfile.mkdtemp()) / "flower_bouquets"
    src = out.with_suffix(".ltl")
    csrc = out.with_suffix(".c")
    src.write_text(program)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)
    return out


def run_port(binary: Path) -> list[int]:
    text = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout
    return [int(line) for line in text.split()]


def run_reference(row: list[int], k: int) -> int:
    text = subprocess.run(
        [sys.executable, str(REFERENCE), "--stdin"],
        input="\n".join(map(str, row + [k])) + "\n",
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return int(text.strip())


def time_it(fn) -> float:
    best = float("inf")
    for _ in range(RUNS):
        start = time.perf_counter()
        fn()
        best = min(best, (time.perf_counter() - start) * 1000)
    return best


def main() -> int:
    if not PORT.exists():
        print(f"missing {PORT}")
        return 1

    rng = random.Random(20261222)
    rows = [[rng.randrange(0, 4) for _ in range(n % 48)] for n in range(ROWS)]
    ks = [1 + (n % 4) for n in range(ROWS)]
    binary = build([(str(r), k) for r, k in zip(rows, ks)])
    answers = run_port(binary)
    for n, (row, k, got) in enumerate(zip(rows, ks, answers)):
        want = run_reference(row, k)
        if got != want:
            print(f"MISMATCH at row {n}: want {want}, got {got}")
            return 1
    print(f"correctness: {ROWS}/{ROWS} rows agree between the port and the reference")

    # The long row is built inside each program: a two-million element literal
    # does not belong in a generated source file.
    body = PORT.read_text().split("fn main()")[0]
    program = body + f"""
fn main() {{
    let mut s = 42
    let mut row: list = []
    for _ in range(0, {LONG_INPUT}) {{
        s = (s * 1103515245 + 12345) % 2147483648
        row = push(row, s % 4)
    }}
    println(str(max_bouquets(row, 3)))
}}
"""
    out = Path(tempfile.mkdtemp()) / "flower_bouquets_long"
    src = out.with_suffix(".ltl")
    csrc = out.with_suffix(".c")
    src.write_text(program)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)
    run_port(out)

    sys.path.insert(0, str(ROOT / "examples"))
    import flower_bouquets_reference as ref  # noqa: E402

    def python_long() -> int:
        s = 42
        row = []
        for _ in range(LONG_INPUT):
            s = (s * 1103515245 + 12345) % 2147483648
            row.append(s % 4)
        return ref.max_bouquets(row, 3)

    ref_ms = time_it(python_long)
    port_ms = time_it(lambda: run_port(out))
    print(f"{LONG_INPUT} flowers: reference {ref_ms:.1f} ms, port {port_ms:.1f} ms, {ref_ms / port_ms:.1f}x faster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
