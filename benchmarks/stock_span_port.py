#!/usr/bin/env python3
"""Port check: correctness and wall time for examples/stock_span.ltl.

Two jobs, in this order:

1. Correctness. 3,280 pseudo-random sequences are answered by the reference
   Python walk, by a brute-force oracle written independently here, and by the
   compiled Lateralus port. All three must agree sequence by sequence.
2. Speed. One long input is timed through the reference and through the
   compiled port.

    python3 benchmarks/stock_span_port.py
"""
from __future__ import annotations

import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "stock_span.ltl"
REFERENCE = ROOT / "benchmarks" / "reference" / "stock_span.py"
SEQUENCES = 3280
LONG_INPUT = 20_000
RUNS = 3


def oracle(prices: list[int]) -> list[int]:
    """Span by definition: count back over every day, no jumps, no stack."""
    out = []
    for i in range(len(prices)):
        width = 0
        for j in range(i, -1, -1):
            if prices[j] > prices[i]:
                break
            width += 1
        out.append(width)
    return out


def build(calls: list[str]) -> Path:
    """A program that answers every call, transpiled to C and compiled."""
    body = EXAMPLE.read_text().split("fn main()")[0]
    program = body + "\nfn main() {\n" + "\n".join(f"    println(spans({c}))" for c in calls) + "\n}\n"
    out = Path(tempfile.mkdtemp()) / "stock_span"
    src = out.with_suffix(".ltl")
    csrc = out.with_suffix(".c")
    src.write_text(program)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)
    return out


def answer_with_port(binary: Path) -> list[list[int]]:
    text = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout
    return [[int(x) for x in row.strip().strip("[]").split(",") if x.strip()] for row in text.strip().splitlines()]


def answer_with_reference(prices: list[int]) -> list[int]:
    text = subprocess.run(
        [sys.executable, str(REFERENCE), "--stdin"],
        input="\n".join(map(str, prices)) + "\n",
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [int(x) for x in text.strip().strip("[]").split(",") if x.strip()]


def time_it(fn) -> float:
    best = float("inf")
    for _ in range(RUNS):
        start = time.perf_counter()
        fn()
        best = min(best, (time.perf_counter() - start) * 1000)
    return best


def main() -> int:
    if not EXAMPLE.exists():
        print(f"missing {EXAMPLE}")
        return 1

    rng = random.Random(20261222)
    sequences = [[rng.randrange(0, 1000) for _ in range(n % 64)] for n in range(SEQUENCES)]

    binary = build([str(s).replace(" ", "") for s in sequences])
    port_answers = answer_with_port(binary)
    if len(port_answers) != SEQUENCES:
        print(f"port answered {len(port_answers)} of {SEQUENCES} sequences")
        return 1
    for n, prices in enumerate(sequences):
        want = oracle(prices)
        for label, got in (("reference", answer_with_reference(prices)), ("port", port_answers[n])):
            if got != want:
                print(f"MISMATCH at sequence {n} ({label}): {prices}\n  want {want}\n  got  {got}")
                return 1
    print(f"correctness: {SEQUENCES}/{SEQUENCES} sequences agree (oracle, reference, port)")

    long_input = [rng.randrange(0, 1000) for _ in range(LONG_INPUT)]
    long_binary = build([str(long_input).replace(" ", "")])
    answer_with_port(long_binary)

    ref_ms = time_it(lambda: answer_with_reference(long_input))
    port_ms = time_it(lambda: answer_with_port(long_binary))
    print(f"{LONG_INPUT} days: reference {ref_ms:.1f} ms, port {port_ms:.1f} ms, {ref_ms / port_ms:.1f}x faster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
