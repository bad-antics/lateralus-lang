#!/usr/bin/env python3
"""Carton audit - Python reference implementation for Lateralus benchmark.

Detects offsetting packing errors and overweight cartons.
Uses a deterministic PRNG for reproducible benchmarking.
"""
import sys


def audit_cartons(planned, actual, item_weight_g, tare_g, limit_kg):
    """Audit cartons for packing discrepancies and overweight.
    
    Args:
        planned: list of planned item counts
        actual: list of actual item counts
        item_weight_g: weight per item in grams
        tare_g: tare weight of carton in grams
        limit_kg: weight limit per carton in kg
    
    Returns:
        tuple: (short, extra, overweight, max_excess_g)
    """
    short = 0
    extra = 0
    overweight = 0
    max_excess_g = 0
    limit_g = limit_kg * 1000
    
    for i in range(len(planned)):
        diff = actual[i] - planned[i]
        if diff < 0:
            short += -diff
        elif diff > 0:
            extra += diff
        
        weight_g = actual[i] * item_weight_g + tare_g
        if weight_g > limit_g:
            overweight += 1
            excess = weight_g - limit_g
            if excess > max_excess_g:
                max_excess_g = excess
    
    return short, extra, overweight, max_excess_g


def generate_and_audit(n, seed=42):
    """Generate n cartons and audit them using deterministic PRNG."""
    # Simple LCG PRNG matching Lateralus implementation
    rng = seed
    planned = []
    actual = []
    
    for _ in range(n):
        # Generate planned count (20-40)
        rng = (rng * 1103515245 + 12345) & 0x7FFFFFFF
        planned_count = 20 + (rng % 21)
        planned.append(planned_count)
        
        # Generate actual count (20-36)
        rng = (rng * 1103515245 + 12345) & 0x7FFFFFFF
        actual_count = 20 + (rng % 17)
        actual.append(actual_count)
    
    return audit_cartons(planned, actual, 480, 850, 18)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "bench":
        # Benchmark mode: run large audit
        short, extra, overweight, max_excess = generate_and_audit(900000)
        print(f"{short} {extra} {overweight} {max_excess}")
    else:
        # Test mode: verify edge cases
        # Edge case 1: offsetting errors (totals balance but per-carton audit fails)
        planned = [35, 27]
        actual = [34, 28]
        short, extra, overweight, max_excess = audit_cartons(planned, actual, 480, 850, 18)
        assert short == 1, f"Expected 1 short, got {short}"
        assert extra == 1, f"Expected 1 extra, got {extra}"
        print(f"Edge case 1 passed: short={short}, extra={extra}")
        
        # Edge case 2: overweight carton
        planned = [36]
        actual = [36]
        short, extra, overweight, max_excess = audit_cartons(planned, actual, 480, 850, 18)
        assert overweight == 1, f"Expected 1 overweight, got {overweight}"
        assert max_excess == 130, f"Expected 130g excess, got {max_excess}"
        print(f"Edge case 2 passed: overweight={overweight}, max_excess={max_excess}g")
        
        # Edge case 3: perfect match
        planned = [30, 30, 30]
        actual = [30, 30, 30]
        short, extra, overweight, max_excess = audit_cartons(planned, actual, 480, 850, 18)
        assert short == 0 and extra == 0 and overweight == 0
        print("Edge case 3 passed: perfect match")
        
        print("\nAll edge cases passed!")
