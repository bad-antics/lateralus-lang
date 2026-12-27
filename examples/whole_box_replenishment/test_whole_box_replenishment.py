#!/usr/bin/env python3
"""Tests for the whole-box replenishment optimizer (404 checks).

4 fixed cases + 400 deterministic pseudo-random cases, each cross-checked
against independent exhaustive enumeration.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from whole_box_replenishment import exhaustive, optimize  # noqa: E402

CHECKS = 0


def check(demand, offers, expected=None):
    global CHECKS
    got = optimize(demand, offers)
    ref = exhaustive(demand, offers)
    assert got == ref, f"DP {got} != exhaustive {ref} for demand={demand} offers={offers}"
    if expected is not None:
        assert got == expected, f"got {got}, expected {expected}"
    # invariants: plan covers demand and matches reported totals
    cost, surplus, count, boxes = got
    if demand > 0:
        units = sum(u for u, _ in boxes)
        assert units >= demand
        assert units - demand == surplus
        assert len(boxes) == count
        assert sum(p for _, p in boxes) == cost
    CHECKS += 1


def main():
    # 1. Spec example from the issue: 17 units, (5,3200) (10,6000) (12,6900)
    check(17, [(5, 3200), (10, 6000), (12, 6900)], (10100, 0, 2, [(5, 3200), (12, 6900)]))
    # 2. Zero demand -> empty plan, zero cost
    check(0, [(5, 3200)], (0, 0, 0, []))
    # 3. Equal cost -> fewer surplus units wins
    check(10, [(5, 100), (6, 100)], (200, 0, 2, [(5, 100), (5, 100)]))
    # 4. Equal cost and surplus -> fewer boxes wins (12 = 6+6 vs 12)
    check(12, [(12, 100), (6, 50)], (100, 0, 1, [(12, 100)]))

    rng = random.Random(20261227)
    for _ in range(400):
        n = rng.randint(1, 4)
        offers = []
        for _ in range(n):
            units = rng.randint(1, 9)
            price = rng.randint(1, 500)
            offers.append((units, price))
        demand = rng.randint(1, 20)
        check(demand, offers)

    assert CHECKS == 404, CHECKS
    print(f"OK: {CHECKS} checks passed (4 fixed + 400 exhaustive cross-checks)")


if __name__ == "__main__":
    main()
