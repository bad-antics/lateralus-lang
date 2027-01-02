"""Cutting stock problem solver with fixed cut allowance for Lateralus.

Minimizes the number of standard-length bars using a descending search that skips equivalent loads.
"""
from __future__ import annotations

from typing import List

def solve_cutting_stock(
    bar_length: int,
    parts: List[int],
    cut_allowance: int,
) -> int:
    """Find the minimum number of standard bars needed for the given parts.

    Each part reserves `cut_allowance` in addition to its length when placed on a bar.
    """
    total_needed_length = sum(p + cut_allowance for p in parts)
    min_bars = (total_needed_length + bar_length - 1) // bar_length
    max_bars = len(parts)

    sorted_parts = sorted(parts, reverse=True)

    for k in range(min_bars, max_bars + 1):
        if _can_pack(sorted_parts, cut_allowance, bar_length, k):
            return k
    return max_bars

def _can_pack(
    parts: List[int],
    allowance: int,
    capacity: int,
    num_bins: int,
) -> bool:
    bins = [0] * num_bins
    return _dfs(parts, 0, allowance, capacity, bins)

def _dfs(
    parts: List[int],
    index: int,
    allowance: int,
    capacity: int,
    bins: List[int],
) -> bool:
    if index == len(parts):
        return True

    part = parts[index]
    needed = part + allowance
    seen = set()

    for i in range(len(bins)):
        if bins[i] + needed <= capacity:
            if bins[i] in seen:
                continue
            seen.add(bins[i])

            bins[i] += needed
            if _dfs(parts, index + 1, allowance, capacity, bins):
                return True
            bins[i] -= needed

            if bins[i] - needed == 0 and not seen:
                break
    return False
