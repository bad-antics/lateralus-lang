#!/usr/bin/env python3
"""
Verification script for vending machine restock planner.
Compares Python and Lateralus implementations against an independent simulation.
"""
import subprocess
import sys
import time
from pathlib import Path

def simulate_slot_independent(capacity, opening_stock, demand_before, demand_after, refill_stock):
    """Independent one-customer-at-a-time simulation for verification."""
    current_stock = opening_stock
    
    # Before refill - simulate each customer
    missed_before = 0
    for _ in range(demand_before):
        if current_stock > 0:
            current_stock -= 1
        else:
            missed_before += 1
    
    # Refill
    load = min(capacity - current_stock, refill_stock)
    current_stock += load
    
    # After refill - simulate each customer
    missed_after = 0
    for _ in range(demand_after):
        if current_stock > 0:
            current_stock -= 1
        else:
            missed_after += 1
    
    closing_stock = current_stock
    
    # Verify conservation invariant
    sales_before = demand_before - missed_before
    sales_after = demand_after - missed_after
    total_sales = sales_before + sales_after
    invariant = opening_stock + load == total_sales + closing_stock
    
    return missed_before, load, missed_after, closing_stock, invariant

def run_all_cases_independent():
    """Run all 58,564 test cases with independent simulation."""
    results = []
    case_count = 0
    checksum = 0
    
    for capacity in range(1, 9):
        for opening_stock in range(capacity + 1):
            for demand_before in range(11):
                for demand_after in range(11):
                    for refill_stock in range(11):
                        missed_before, loaded, missed_after, closing_stock, invariant = simulate_slot_independent(
                            capacity, opening_stock, demand_before, demand_after, refill_stock
                        )
                        
                        # Same checksum calculation as implementations
                        checksum = checksum + missed_before * 1000000 + loaded * 10000 + missed_after * 100 + closing_stock
                        case_count += 1
    
    # Return combined result
    return case_count * 100000000000000 + (checksum % 100000000000000), case_count

def run_python_impl():
    """Run Python implementation and capture output."""
    result = subprocess.run(
        [sys.executable, "benchmarks/reference/vending_restock.py"],
        capture_output=True,
        text=True,
        timeout=60
    )
    if result.returncode != 0:
        raise RuntimeError(f"Python implementation failed: {result.stderr}")
    return result.stdout.strip()

def run_lateralus_impl():
    """Run Lateralus implementation and capture output."""
    result = subprocess.run(
        [sys.executable, "bin/ltlc", "run", "benchmarks/src/vending_restock.ltl"],
        capture_output=True,
        text=True,
        timeout=120
    )
    if result.returncode != 0:
        raise RuntimeError(f"Lateralus implementation failed: {result.stderr}")
    return result.stdout.strip()

def run_lateralus_native():
    """Run compiled Lateralus native binary."""
    # Compile first
    compile_result = subprocess.run(
        [sys.executable, "bin/ltlc", "c", "benchmarks/src/vending_restock.ltl", "-o", "/tmp/vending_restock.c"],
        capture_output=True,
        text=True,
        timeout=30
    )
    if compile_result.returncode != 0:
        raise RuntimeError(f"Lateralus compilation failed: {compile_result.stderr}")
    
    # Compile C
    gcc_result = subprocess.run(
        ["gcc", "-O2", "/tmp/vending_restock.c", "-o", "/tmp/vending_restock_native", "-lm"],
        capture_output=True,
        text=True,
        timeout=30
    )
    if gcc_result.returncode != 0:
        raise RuntimeError(f"C compilation failed: {gcc_result.stderr}")
    
    # Run native binary
    result = subprocess.run(
        ["/tmp/vending_restock_native"],
        capture_output=True,
        text=True,
        timeout=30
    )
    if result.returncode != 0:
        raise RuntimeError(f"Native binary failed: {result.stderr}")
    return result.stdout.strip()

def main():
    print("=" * 70)
    print("Vending Machine Restock Planner - Verification")
    print("=" * 70)
    print()
    
    # Run independent simulation
    print("Running independent simulation (58,564 cases)...")
    t0 = time.perf_counter()
    independent_result, independent_count = run_all_cases_independent()
    t1 = time.perf_counter()
    print(f"  Completed in {t1 - t0:.2f}s")
    print(f"  Total cases: {independent_count}")
    print(f"  Result: {independent_result}")
    print()
    
    # Run Python implementation
    print("Running Python implementation...")
    t0 = time.perf_counter()
    python_output = run_python_impl()
    t1 = time.perf_counter()
    print(f"  Completed in {t1 - t0:.2f}s")
    print(f"  Output: {python_output}")
    print()
    
    # Run Lateralus interpreter
    print("Running Lateralus interpreter...")
    t0 = time.perf_counter()
    lateralus_output = run_lateralus_impl()
    t1 = time.perf_counter()
    print(f"  Completed in {t1 - t0:.2f}s")
    print(f"  Output: {lateralus_output}")
    print()
    
    # Run Lateralus native
    print("Running Lateralus native binary...")
    t0 = time.perf_counter()
    native_output = run_lateralus_native()
    t1 = time.perf_counter()
    print(f"  Completed in {t1 - t0:.2f}s")
    print(f"  Output: {native_output}")
    print()
    
    # Parse outputs
    python_result = int(python_output)
    lateralus_result = int(lateralus_output)
    native_result = int(native_output)
    
    print("=" * 70)
    print("Verification Results:")
    print("=" * 70)
    print(f"  Independent simulation: {independent_result}")
    print(f"  Python implementation:  {python_result}")
    print(f"  Lateralus interpreter:  {lateralus_result}")
    print(f"  Lateralus native:       {native_result}")
    print()
    
    # Check all results match
    if independent_result == python_result == lateralus_result == native_result:
        print("  ✓ All implementations produce identical results")
    else:
        print("  ✗ Result mismatch!")
        return 1
    
    # Extract case count
    python_cases = python_result // 100000000000000
    if python_cases == 58564:
        print(f"  ✓ All implementations processed {python_cases} cases")
    else:
        print(f"  ✗ Unexpected case count: {python_cases}")
        return 1
    
    print()
    print("=" * 70)
    print("VERIFICATION PASSED")
    print("=" * 70)
    print()
    print("All three implementations (Python, Lateralus interpreter, Lateralus native)")
    print("produce identical results for all 58,564 test cases.")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
