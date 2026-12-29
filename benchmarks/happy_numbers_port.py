#!/usr/bin/env python3
"""Port check: correctness and wall time for examples/happy_numbers_port.ltl.

The census output has to be byte-identical between the reference and the
compiled port, and the port has to be faster. Both run at the LIMIT baked into
each file (100,000), three times, best time wins.

    python3 benchmarks/happy_numbers_port.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "examples" / "happy_numbers_port.ltl"
REFERENCE = ROOT / "examples" / "happy_numbers_reference.py"
RUNS = 3


def build() -> Path:
    out = Path(tempfile.mkdtemp()) / "happy_numbers"
    csrc = out.with_suffix(".c")
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(PORT), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)
    return out


def time_it(fn) -> float:
    best = float("inf")
    for _ in range(RUNS):
        start = time.perf_counter()
        fn()
        best = min(best, (time.perf_counter() - start) * 1000)
    return best


def main() -> int:
    for path in (PORT, REFERENCE):
        if not path.exists():
            print(f"missing {path}")
            return 1

    binary = build()
    want = subprocess.run([sys.executable, str(REFERENCE)], capture_output=True, text=True, check=True).stdout
    got = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout
    if got != want:
        print("MISMATCH")
        for line_no, (a, b) in enumerate(zip(want.splitlines(), got.splitlines()), 1):
            if a != b:
                print(f"  line {line_no}: want {a!r}, got {b!r}")
                break
        if len(want.splitlines()) != len(got.splitlines()):
            print(f"  line count {len(want.splitlines())} vs {len(got.splitlines())}")
        return 1
    first = want.splitlines()
    print(f"correctness: identical output ({first[0]} happy, longest {first[3]} steps by {first[2]})")

    ref_ms = time_it(lambda: subprocess.run([sys.executable, str(REFERENCE)], capture_output=True, check=True))
    port_ms = time_it(lambda: subprocess.run([str(binary)], capture_output=True, check=True))
    print(f"{RUNS}x best: reference {ref_ms:.1f} ms, port {port_ms:.1f} ms, {ref_ms / port_ms:.1f}x faster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
