#!/usr/bin/env python3
"""Python reference for examples/airflow_targets.ltl.

The Lateralus example uses the same integer arithmetic and deterministic
LCG workload. Run without arguments for the human-readable summary, or
with --bench N for N benchmark passes.
"""
from __future__ import annotations

import argparse
import time


def check_outlet(target: int, reading: int, tolerance_pct: int) -> int:
    diff = reading - target
    limit = target * tolerance_pct // 100
    if abs(diff) <= limit:
        return 0
    return -1 if diff < 0 else 1


def summarize(target: int, readings: list[int], tolerance_pct: int) -> tuple[int, int, int, int]:
    low = high = shortfall = excess = 0
    for r in readings:
        status = check_outlet(target, r, tolerance_pct)
        if status < 0:
            low += 1
            shortfall += target - r
        elif status > 0:
            high += 1
            excess += r - target
    return low, high, shortfall, excess


def bench_readings() -> tuple[int, int, int, int]:
    x = 12345
    low = high = shortfall = excess = 0
    for _ in range(100_000):
        x = (x * 1103515245 + 12345) % 2147483648
        reading = 300 + x % 201
        status = check_outlet(400, reading, 10)
        if status < 0:
            low += 1
            shortfall += 400 - reading
        elif status > 0:
            high += 1
            excess += reading - 400
    return low, high, shortfall, excess


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", type=int, metavar="N", help="run N benchmark passes")
    args = ap.parse_args()

    low, high, shortfall, excess = summarize(400, [360, 440, 359, 441], 10)
    print("low")
    print(low)
    print("high")
    print(high)
    print("shortfall")
    print(shortfall)
    print("excess")
    print(excess)
    print("balanced")
    print(summarize(400, [360, 440, 400, 390], 10)[0])
    print("bench:")
    bl, bh, bs, be = bench_readings()
    print(bl)
    print(bh)
    print(bs)
    print(be)

    if args.bench:
        start = time.perf_counter()
        for _ in range(args.bench):
            bench_readings()
        elapsed = time.perf_counter() - start
        print(f"python_seconds={elapsed:.6f} passes={args.bench}")


if __name__ == "__main__":
    main()
