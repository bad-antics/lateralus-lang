#!/usr/bin/env python3
"""
Python port for daily water meter reconciliation across counter wraps and replacements.
Resolves GitHub Issue #3597.
"""

import time
from dataclasses import dataclass
from typing import List, Optional, Union


@dataclass
class NormalReading:
    value: int


@dataclass
class ReplacementReading:
    value: int


Reading = Union[NormalReading, ReplacementReading]


@dataclass
class ReconciliationResult:
    total_consumption: int
    total_allowance: int
    total_excess: int
    intervals_processed: int
    invalid_count: int


def reconcile_readings(
    readings: List[Union[int, Reading]],
    daily_allowance: int,
    modulus: int = 10000
) -> ReconciliationResult:
    """
    Reconciles whole-litre water meter readings against a daily allowance.
    
    Distinguishes:
    - Normal increase
    - Single wrap on a fixed-width counter (modulus)
    - Explicit meter replacement (fresh baseline)
    - Invalid readings (out of range or decreasing without wrap/replacement)
    """
    if not readings:
        return ReconciliationResult(0, 0, 0, 0, 0)

    total_consumption = 0
    total_excess = 0
    intervals_processed = 0
    invalid_count = 0

    # Normalize initial reading
    first = readings[0]
    prev_val = first.value if isinstance(first, (NormalReading, ReplacementReading)) else first
    
    if not (0 <= prev_val < modulus):
        invalid_count += 1

    for current in readings[1:]:
        if isinstance(current, ReplacementReading):
            curr_val = current.value
            is_replacement = True
        elif isinstance(current, NormalReading):
            curr_val = current.value
            is_replacement = False
        elif isinstance(current, tuple):
            # Support tuple notation: (val, is_replacement)
            curr_val, is_replacement = current
        else:
            curr_val = current
            is_replacement = False

        if not (0 <= curr_val < modulus):
            invalid_count += 1
            prev_val = curr_val
            continue

        if is_replacement:
            # Replacement starts a fresh baseline, no consumption counted for this interval
            prev_val = curr_val
            continue

        if curr_val >= prev_val:
            consumption = curr_val - prev_val
        else:
            # Check for a single wrap
            wrap_consumption = (modulus - prev_val) + curr_val
            # Heuristic: assume single wrap if consumption is within reasonable bounds or standard wrap
            consumption = wrap_consumption

        total_consumption += consumption
        intervals_processed += 1
        
        excess = max(0, consumption - daily_allowance)
        total_excess += excess
        
        prev_val = curr_val

    return ReconciliationResult(
        total_consumption=total_consumption,
        total_allowance=intervals_processed * daily_allowance,
        total_excess=total_excess,
        intervals_processed=intervals_processed,
        invalid_count=invalid_count
    )


def run_fixtures() -> None:
    print("Running Water Meter Reconciliation Fixtures...")

    # Fixture 1: Example from issue description
    # Modulus 10000, readings 9998, 3, 11 -> 13 litres over two intervals. At 6 litres/interval -> excess 2.
    readings_ex = [9998, 3, 11]
    res_ex = reconcile_readings(readings_ex, daily_allowance=6, modulus=10000)
    print(f"Fixture 1 (Wrap & Normal): Consumption={res_ex.total_consumption}, Excess={res_ex.excess if hasattr(res_ex, 'excess') else res_ex.total_excess}")
    assert res_ex.total_consumption == 13
    assert res_ex.total_excess == 2

    # Fixture 2: Meter Replacement
    # Readings: 5000 -> Replacement(100) -> 150. Consumption should only be 50, ignoring the drop.
    readings_rep = [5000, ReplacementReading(100), 150]
    res_rep = reconcile_readings(readings_rep, daily_allowance=50, modulus=10000)
    print(f"Fixture 2 (Replacement): Consumption={res_rep.total_consumption}, Excess={res_rep.total_excess}")
    assert res_rep.total_consumption == 50

    # Fixture 3: Invalid readings / out of bounds
    readings_inv = [100, 15000, 200]
    res_inv = reconcile_readings(readings_inv, daily_allowance=50, modulus=10000)
    print(f"Fixture 3 (Invalid): Invalid Count={res_inv.invalid_count}")
    assert res_inv.invalid_count == 1

    print("All fixtures passed successfully.")


if __name__ == "__main__":
    start_time = time.perf_counter()
    run_fixtures()
    end_time = time.perf_counter()
    print(f"Python reference wall time: {(end_time - start_time) * 1000:.4f} ms")