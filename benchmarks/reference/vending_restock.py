"""Vending machine restock planner - Python reference implementation.

Simulates a vending machine slot with:
- Opening stock
- Customer demand before refill
- Refill from truck (limited by capacity and available stock)
- Customer demand after refill

Tracks missed sales and closing inventory.
"""


def min_val(a, b):
    """Return minimum of two values."""
    return a if a < b else b


def run_all_cases():
    """Run all 58,564 test cases and return combined result."""
    checksum = 0
    case_count = 0
    
    # Capacity: 1 to 8
    for capacity in range(1, 9):
        # Opening stock: 0 to capacity
        for opening_stock in range(capacity + 1):
            # Demand before: 0 to 10
            for demand_before in range(11):
                # Demand after: 0 to 10
                for demand_after in range(11):
                    # Refill stock: 0 to 10
                    for refill_stock in range(11):
                        # Simulate slot inline
                        current_stock = opening_stock
                        
                        # Before refill
                        sales_before = min_val(current_stock, demand_before)
                        missed_before = demand_before - sales_before
                        current_stock = current_stock - sales_before
                        
                        # Refill
                        space = capacity - current_stock
                        load = min_val(space, refill_stock)
                        current_stock = current_stock + load
                        
                        # After refill
                        sales_after = min_val(current_stock, demand_after)
                        missed_after = demand_after - sales_after
                        current_stock = current_stock - sales_after
                        
                        closing_stock = current_stock
                        
                        # Verify conservation: opening + loaded = sales + closing
                        total_sales = sales_before + sales_after
                        invariant = opening_stock + load == total_sales + closing_stock
                        
                        # Simple hash: accumulate values
                        checksum = checksum + missed_before * 1000000 + load * 10000 + missed_after * 100 + closing_stock
                        case_count = case_count + 1
    
    # Return combined result: case_count in high bits, checksum in low bits
    return case_count * 100000000000000 + (checksum % 100000000000000)


def main():
    result = run_all_cases()
    print(result)


if __name__ == "__main__":
    main()
