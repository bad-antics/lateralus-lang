#!/usr/bin/env python3
"""Circular shuttle stop — reference for the Lateralus port.

Stops sit equally spaced on a loop. Passengers at each stop walk to the chosen
stop either way round, so the distance from j to i is min(|i-j|, n-|i-j|).
Pick the stop with the smallest total weighted distance; ties go to the lowest
index.

    python3 examples/shuttle_stop_reference.py              # sample input
    python3 examples/shuttle_stop_reference.py --stdin      # one count per line
"""
from __future__ import annotations

import sys

SAMPLE = [2, 0, 0, 1, 3]


def best_stop(counts: list[int]) -> tuple[int, int]:
    n = len(counts)
    if n == 0:
        return -1, 0
    best_index = 0
    best_cost = None
    for i in range(n):
        total = 0
        for j, count in enumerate(counts):
            if count:
                gap = i - j
                if gap < 0:
                    gap = -gap
                if n - gap < gap:
                    gap = n - gap
                total += count * gap
        if best_cost is None or total < best_cost:
            best_cost = total
            best_index = i
    return best_index, best_cost


def main() -> int:
    if "--stdin" in sys.argv:
        counts = [int(line) for line in sys.stdin if line.strip()]
    else:
        counts = SAMPLE
    index, cost = best_stop(counts)
    print(index)
    print(cost)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
