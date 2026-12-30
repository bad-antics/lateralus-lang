"""
Python reference implementation for sequent-peak reservoir storage sizing.
This is the baseline for comparing against the Lateralus implementation.
"""

def sequent_peak_storage(inflows: list, demand: int) -> int:
    """
    Compute required storage using sequent-peak algorithm.
    
    Args:
        inflows: Repeating inflow series
        demand: Constant demand per period
        
    Returns:
        Required storage capacity, or -1 if demand is unsustainable
    """
    n = len(inflows)
    if n == 0:
        return 0
    
    # Check if demand is sustainable
    total_inflow = sum(inflows)
    total_demand = demand * n
    if total_inflow < total_demand:
        return -1  # Unsustainable
    
    # Compute cumulative net flow over two cycles
    cum = []
    total = 0
    for i in range(2 * n):
        total += inflows[i % n] - demand
        cum.append(total)
    
    # Find peak (maximum cumulative value)
    peak = max(cum)
    peak_idx = cum.index(peak)
    
    # Find trough after peak (minimum cumulative value after the peak)
    trough = min(cum[peak_idx:])
    
    return peak - trough


def exhaustive_storage(inflows: list, demand: int) -> int:
    """
    Exhaustive reference: simulate storage over multiple cycles.
    
    Args:
        inflows: Repeating inflow series
        demand: Constant demand per period
        
    Returns:
        Required storage capacity, or -1 if demand is unsustainable
    """
    n = len(inflows)
    if n == 0:
        return 0
    
    # Check sustainability
    total_inflow = sum(inflows)
    if total_inflow < demand * n:
        return -1
    
    # Simulate with increasing storage until we find one that works
    for storage in range(total_inflow + 1):
        level = storage
        ok = True
        for cycle in range(3):  # Check 3 cycles to be sure
            for i in range(n):
                level += inflows[i] - demand
                if level < 0:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return storage
    
    return -1


if __name__ == "__main__":
    # Test case from issue: inflows [1, 8, 2, 1], demand 3
    # Expected storage: 5
    inflows1 = [1, 8, 2, 1]
    demand1 = 3
    storage1 = sequent_peak_storage(inflows1, demand1)
    print(f"Test 1: inflows={inflows1}, demand={demand1}")
    print(f"  Sequent-peak storage: {storage1} (expected 5)")
    
    # Test case 2: constant inflow equals demand
    inflows2 = [5, 5, 5, 5]
    demand2 = 5
    storage2 = sequent_peak_storage(inflows2, demand2)
    print(f"\nTest 2: inflows={inflows2}, demand={demand2}")
    print(f"  Storage: {storage2} (expected 0)")
    
    # Test case 3: unsustainable demand
    inflows3 = [1, 2, 3, 4]
    demand3 = 10
    storage3 = sequent_peak_storage(inflows3, demand3)
    print(f"\nTest 3: inflows={inflows3}, demand={demand3}")
    print(f"  Storage: {storage3} (expected -1, unsustainable)")
    
    # Test case 4: single element
    inflows4 = [10]
    demand4 = 5
    storage4 = sequent_peak_storage(inflows4, demand4)
    print(f"\nTest 4: inflows={inflows4}, demand={demand4}")
    print(f"  Storage: {storage4} (expected 0)")
    
    # Test case 5: varying pattern
    inflows5 = [2, 6, 4, 8]
    demand5 = 5
    storage5 = sequent_peak_storage(inflows5, demand5)
    print(f"\nTest 5: inflows={inflows5}, demand={demand5}")
    print(f"  Storage: {storage5} (expected 3)")
    
    # Test case 6: simple case
    inflows6 = [1, 3]
    demand6 = 2
    storage6 = sequent_peak_storage(inflows6, demand6)
    print(f"\nTest 6: inflows={inflows6}, demand={demand6}")
    print(f"  Storage: {storage6} (expected 1)")
