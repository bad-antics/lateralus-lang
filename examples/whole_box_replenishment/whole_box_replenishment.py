#!/usr/bin/env python3
"""Whole-box replenishment optimizer — Python reference.

Given a demand in whole units and a list of box offers ``(units, price_cents)``,
choose a multiset of boxes whose total units cover the demand while optimizing,
lexicographically:

1. total cost (cents)       — minimise
2. surplus units            — minimise (total_units - demand)
3. number of boxes          — minimise

Boxes may be bought more than once (unbounded). Prices must be non-negative
and every box must contain at least one unit.

Algorithm: exact DP over total units.  Any optimal plan has total units
``< demand + max_offer_units`` (otherwise dropping one box would still cover
the demand and improve cost / surplus / count), so the DP state space is
finite and the result is provably optimal.
"""
from __future__ import annotations

INF = 10**15


def optimize(demand: int, offers: list[tuple[int, int]]):
    """Return ``(cost_cents, surplus_units, box_count, boxes)``.

    ``boxes`` is the chosen multiset as a sorted list of ``(units, price_cents)`` pairs.
    """
    if demand < 0:
        raise ValueError("demand must be >= 0")
    for units, price in offers:
        if units <= 0:
            raise ValueError("each offer needs units > 0")
        if price < 0:
            raise ValueError("price must be >= 0")
    if demand == 0:
        return 0, 0, 0, []
    if not offers:
        raise ValueError("demand > 0 requires at least one offer")

    max_units = max(u for u, _ in offers)
    limit = demand + max_units  # exclusive upper bound on total units
    cost = [INF] * limit
    count = [0] * limit
    prev = [-1] * limit
    pick = [-1] * limit
    cost[0] = 0

    for u in range(limit):
        if cost[u] == INF:
            continue
        base_c = cost[u]
        base_k = count[u]
        for i, (units, price) in enumerate(offers):
            v = u + units
            if v >= limit:
                continue
            c = base_c + price
            k = base_k + 1
            if c < cost[v] or (c == cost[v] and k < count[v]):
                cost[v] = c
                count[v] = k
                prev[v] = u
                pick[v] = i

    best_u = -1
    best_key = None
    for u in range(demand, limit):
        if cost[u] == INF:
            continue
        key = (cost[u], u - demand, count[u])
        if best_key is None or key < best_key:
            best_key = key
            best_u = u
    if best_u < 0:
        raise ValueError("no combination of offers covers the demand")

    boxes = []
    u = best_u
    while u > 0:
        i = pick[u]
        boxes.append(offers[i])
        u = prev[u]
    boxes.sort()
    return best_key[0], best_key[1], best_key[2], boxes


def exhaustive(demand: int, offers: list[tuple[int, int]]):
    """Independent brute-force reference used only by the test-suite.

    Enumerates every multiset with total units < demand + max_offer_units and
    returns the same shape as :func:`optimize` (or ``None`` if unreachable).
    """
    if demand == 0:
        return 0, 0, 0, []
    if not offers:
        return None
    max_units = max(u for u, _ in offers)
    limit = demand + max_units
    best = [None]

    def rec(i: int, units: int, cost: int, n: int, chosen: list[int]):
        if units >= demand:
            key = (cost, units - demand, n)
            if best[0] is None or key < best[0][0]:
                best[0] = (key, list(chosen))
            return
        if i == len(offers):
            return
        u_i, p_i = offers[i]
        k = 0
        while units + k * u_i < limit:
            rec(i + 1, units + k * u_i, cost + k * p_i, n + k, chosen + [i] * k)
            k += 1

    rec(0, 0, 0, 0, [])
    if best[0] is None:
        return None
    (cost, surplus, n), chosen = best[0]
    boxes = sorted(offers[i] for i in chosen)
    return cost, surplus, n, boxes


if __name__ == "__main__":
    offers = [(5, 3200), (10, 6000), (12, 6900)]
    cost, surplus, count, boxes = optimize(17, offers)
    print(f"demand=17 offers={offers}")
    print(f"cost={cost} surplus={surplus} boxes={count} plan={boxes}")
