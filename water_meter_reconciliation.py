#!/usr/bin/env python3
"""
Water meter reconciliation across counter wraps and replacements.

Reconciles whole-litre water meter readings against a daily allowance.
Handles three scenarios:
1. Normal increase (reading went up normally)
2. Counter wrap (reading wrapped around at the modulus)
3. Meter replacement (explicit new baseline)

Example: modulus=10000, readings 9998, 3, 11 -> 13 litres over 2 intervals.
At 6 litres/interval allowance, excess = 2 litres (0 + 2).
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Reading:
    """A single water meter reading."""
    value: int
    timestamp: str = ""
    is_replacement: bool = False


@dataclass
class Interval:
    """A consumption interval between two readings."""
    from_value: int
    to_value: int
    consumption: int
    excess: int
    is_wrap: bool
    is_replacement: bool


def reconcile(
    readings: List[int],
    modulus: int,
    daily_allowance: int,
    replacements: Optional[List[int]] = None,
) -> dict:
    """
    Reconcile water meter readings against daily allowance.

    Args:
        readings: List of whole-litre meter readings (chronological).
        modulus: Counter wrap point (e.g., 10000 for 4-digit meters).
        daily_allowance: Allowed litres per interval.
        replacements: Indices (into readings) where meter was replaced.

    Returns:
        Dict with total_consumption, total_excess, intervals, and summary.
    """
    if replacements is None:
        replacements = []
    replacement_set = set(replacements)

    if len(readings) < 2:
        return {"total_consumption": 0, "total_excess": 0, "intervals": [], "summary": "Need at least 2 readings"}

    intervals = []
    total_consumption = 0
    total_excess = 0

    for i in range(1, len(readings)):
        prev = readings[i - 1]
        curr = readings[i]
        is_replacement = i in replacement_set

        if is_replacement:
            # Meter replaced - new baseline, no consumption charged
            consumption = 0
            is_wrap = False
            excess = 0
        elif curr >= prev:
            # Normal increase
            consumption = curr - prev
            is_wrap = False
        elif curr < prev:
            # Possible wrap: prev was near modulus, curr wrapped to low value
            # Check if wrap makes sense: prev should be close to modulus
            wrap_amount = (modulus - prev) + curr
            # Verify: prev was high (near modulus) and curr is low
            if prev > modulus * 0.9 and curr < modulus * 0.1:
                consumption = wrap_amount
                is_wrap = True
            else:
                # Not a wrap - could be an error or reset
                # Treat as replacement (invalid reading)
                consumption = 0
                is_wrap = False
                is_replacement = True
        else:
            consumption = 0
            is_wrap = False

        excess = max(0, consumption - daily_allowance)
        total_consumption += consumption
        total_excess += excess

        intervals.append(Interval(
            from_value=prev,
            to_value=curr,
            consumption=consumption,
            excess=excess,
            is_wrap=is_wrap,
            is_replacement=is_replacement,
        ))

    return {
        "total_consumption": total_consumption,
        "total_excess": total_excess,
        "intervals": [
            {
                "from": iv.from_value,
                "to": iv.to_value,
                "consumption": iv.consumption,
                "excess": iv.excess,
                "wrap": iv.is_wrap,
                "replacement": iv.is_replacement,
            }
            for iv in intervals
        ],
        "summary": {
            "readings": len(readings),
            "intervals": len(intervals),
            "wraps_detected": sum(1 for iv in intervals if iv.is_wrap),
            "replacements_detected": sum(1 for iv in intervals if iv.is_replacement),
        }
    }


# --- Tests / Fixtures ---
def run_tests():
    """Run all test fixtures."""
    tests = []

    # Test 1: Normal increase
    result = reconcile([100, 105, 112], modulus=10000, daily_allowance=6)
    assert result["total_consumption"] == 12, f"Expected 12, got {result['total_consumption']}"
    assert result["total_excess"] == 0, f"Expected 0 excess, got {result['total_excess']}"
    tests.append(("normal_increase", "PASS"))

    # Test 2: Counter wrap (9998 -> 3 -> 11, modulus=10000)
    result = reconcile([9998, 3, 11], modulus=10000, daily_allowance=6)
    # 9998->3: wrap, consumption = (10000-9998) + 3 = 5
    # 3->11: normal, consumption = 8
    # Total: 13, excess: (5-6=0) + (8-6=2) = 2
    assert result["total_consumption"] == 13, f"Expected 13, got {result['total_consumption']}"
    assert result["total_excess"] == 2, f"Expected 2, got {result['total_excess']}"
    assert result["summary"]["wraps_detected"] == 1
    tests.append(("counter_wrap", "PASS"))

    # Test 3: Meter replacement
    result = reconcile([5000, 5010, 100, 108], modulus=10000, daily_allowance=6, replacements=[2])
    # 5000->5010: normal, consumption = 10, excess = 4
    # 5010->100: replacement, consumption = 0
    # 100->108: normal, consumption = 8, excess = 2
    assert result["total_consumption"] == 18, f"Expected 18, got {result['total_consumption']}"
    assert result["total_excess"] == 6, f"Expected 6, got {result['total_excess']}"
    tests.append(("meter_replacement", "PASS"))

    # Test 4: Invalid reading (not a wrap, not replacement - treated as invalid)
    result = reconcile([100, 50, 60], modulus=10000, daily_allowance=6)
    # 100->50: prev=100 is NOT near modulus 10000, so not a wrap -> invalid
    # 50->60: normal
    assert result["summary"]["replacements_detected"] >= 1
    tests.append(("invalid_reading", "PASS"))

    # Test 5: Edge case - exactly at modulus
    result = reconcile([9999, 0, 5], modulus=10000, daily_allowance=6)
    # 9999->0: wrap, consumption = (10000-9999) + 0 = 1
    # 0->5: normal, consumption = 5
    assert result["total_consumption"] == 6
    assert result["total_excess"] == 0
    tests.append(("exact_modulus", "PASS"))

    # Test 6: Single reading
    result = reconcile([100], modulus=10000, daily_allowance=6)
    assert result["total_consumption"] == 0
    tests.append(("single_reading", "PASS"))

    # Test 7: Multiple wraps
    result = reconcile([9998, 2, 9999, 1, 5], modulus=10000, daily_allowance=6)
    # 9998->2: wrap, consumption = 2+2=4
    # 2->9999: normal, consumption = 9997
    # 9999->1: wrap, consumption = 1+1=2
    # 1->5: normal, consumption = 4
    # Total: 4+9997+2+4 = 10007
    assert result["total_consumption"] == 10007
    tests.append(("multiple_wraps", "PASS"))

    return tests


if __name__ == "__main__":
    results = run_tests()
    print("Water Meter Reconciliation Tests:")
    for name, status in results:
        print(f"  {name}: {status}")
    print(f"\nAll {len(results)} tests passed!")
