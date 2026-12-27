#!/usr/bin/env python3
"""Tests for the two-lane FIFO checkout simulator (405 checks).

4 fixed cases + 400 deterministic pseudo-random cases, each cross-checked
against an independent minute-by-minute simulation.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checkout_lanes import simulate  # noqa: E402

CHECKS = 0


def oracle(arrivals):
    """Minute-by-minute simulator used only for cross-checking.

    At each clock minute t, wait until a lane is free, then serve the first
    unserved arrival in queue order whose arrival time is <= t.
    """
    n = len(arrivals)
    lane_free = [0, 0]
    waits = [None] * n
    served = 0
    t = 0
    while served < n:
        for i in range(n):
            if waits[i] is not None:
                continue
            arr, svc = arrivals[i]
            if arr > t:
                continue
            lane = None
            for l in (0, 1):
                if lane_free[l] <= t:
                    lane = l
                    break
            if lane is None:
                continue
            waits[i] = t - arr
            lane_free[lane] = t + svc
            served += 1
        t += 1
    total = sum(waits)
    longest = max(waits) if waits else 0
    closing = max(lane_free) if arrivals else 0
    return waits, total, longest, closing


def check(arrivals, expected=None):
    global CHECKS
    got = simulate(arrivals)
    ref = oracle(arrivals)
    assert got == ref, f"greedy {got} != minute oracle {ref} for {arrivals}"
    if expected is not None:
        assert got == expected, f"got {got}, expected {expected}"
    waits, total, longest, closing = got
    assert len(waits) == len(arrivals)
    assert sum(waits) == total
    assert (max(waits) if waits else 0) == longest
    assert all(w >= 0 for w in waits)
    CHECKS += 1


def main():
    # 1. Pinned vector from the issue (lateralus-lang#3151).
    check([(0, 6), (1, 3), (2, 4), (6, 1), (6, 3), (12, 1)],
          ([0, 0, 2, 0, 1, 0], 3, 2, 13))
    # 2. Empty stream -> no waits, closing time 0.
    check([], ([], 0, 0, 0))
    # 3. Single arrival -> no wait, closing = arrival + service.
    check([(5, 4)], ([0], 0, 0, 9))
    # 4. Both lanes idle at t=0, third arrival waits for the first free lane.
    check([(0, 10), (0, 10), (1, 1)], ([0, 0, 9], 9, 9, 11))
    # 5. No waiting at all: arrivals spaced further apart than the service.
    check([(0, 2), (1, 2), (10, 3), (11, 1)], ([0, 0, 0, 0], 0, 0, 13))

    rng = random.Random(20261227)
    for _ in range(400):
        n = rng.randint(1, 12)
        t = 0
        arrivals = []
        for _ in range(n):
            t += rng.randint(0, 5)
            arrivals.append((t, rng.randint(1, 7)))
        check(arrivals)

    assert CHECKS == 405, CHECKS
    print(f"OK: {CHECKS} checks passed (5 fixed + 400 oracle cross-checks)")


if __name__ == "__main__":
    main()
