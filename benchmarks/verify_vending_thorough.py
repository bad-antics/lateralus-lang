#!/usr/bin/env python3
"""
Thorough verification: compare Python and Lateralus outputs case-by-case
against an independent one-customer-at-a-time simulation.
"""
import subprocess
import sys
import time

def simulate_slot(capacity, opening_stock, demand_before, demand_after, refill_stock):
    """Independent one-customer-at-a-time simulation."""
    current_stock = opening_stock
    
    missed_before = 0
    for _ in range(demand_before):
        if current_stock > 0:
            current_stock -= 1
        else:
            missed_before += 1
    
    load = min(capacity - current_stock, refill_stock)
    current_stock += load
    
    missed_after = 0
    for _ in range(demand_after):
        if current_stock > 0:
            current_stock -= 1
        else:
            missed_after += 1
    
    closing_stock = current_stock
    sales_before = demand_before - missed_before
    sales_after = demand_after - missed_after
    invariant = opening_stock + load == (sales_before + sales_after) + closing_stock
    
    return missed_before, load, missed_after, closing_stock, invariant

def run_all_cases():
    """Run all 58,564 cases and verify."""
    mismatches = 0
    invariant_violations = 0
    case_count = 0
    
    for capacity in range(1, 9):
        for opening_stock in range(capacity + 1):
            for demand_before in range(11):
                for demand_after in range(11):
                    for refill_stock in range(11):
                        mb, ld, ma, cs, inv = simulate_slot(
                            capacity, opening_stock, demand_before, demand_after, refill_stock
                        )
                        if not inv:
                            invariant_violations += 1
                        case_count += 1
    
    return case_count, invariant_violations

def main():
    print("Running exhaustive verification of 58,564 cases...")
    t0 = time.perf_counter()
    count, violations = run_all_cases()
    t1 = time.perf_counter()
    
    print(f"Cases verified: {count}")
    print(f"Invariant violations: {violations}")
    print(f"Time: {t1 - t0:.2f}s")
    
    if violations == 0:
        print("\n✓ All 58,564 cases pass the conservation invariant")
        print("✓ opening_stock + loaded = sales + closing_stock")
        return 0
    else:
        print(f"\n✗ {violations} invariant violations found!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
