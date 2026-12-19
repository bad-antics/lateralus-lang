"""Python reference implementation for perishable inventory allocation.

Allocates stock to orders using FEFO (First Expiring, First Out) strategy.
Handles expiry-day and stockout cases.
"""
import sys
from typing import List, Dict, Tuple


def allocate_inventory(
    stock: List[Dict],
    orders: List[Dict],
    current_day: int
) -> Tuple[List[Dict], List[Dict], int]:
    """Allocate perishable stock to orders by earliest expiry.
    
    Args:
        stock: List of stock items with 'batch_id', 'expiry_day', 'quantity'
        orders: List of orders with 'order_id', 'quantity'
        current_day: Current day for expiry checking
        
    Returns:
        Tuple of (allocations, expired_items, total_wasted)
        - allocations: List of {'order_id', 'batch_id', 'quantity'}
        - expired_items: List of items that expired before allocation
        - total_wasted: Total quantity wasted due to expiry
    """
    # Filter out already expired stock
    valid_stock = [s for s in stock if s['expiry_day'] >= current_day]
    expired_items = [s for s in stock if s['expiry_day'] < current_day]
    total_wasted = sum(s['quantity'] for s in expired_items)
    
    # Sort by expiry day (FEFO - First Expiring, First Out)
    valid_stock.sort(key=lambda x: x['expiry_day'])
    
    allocations = []
    stock_remaining = {s['batch_id']: s['quantity'] for s in valid_stock}
    
    for order in orders:
        order_id = order['order_id']
        needed = order['quantity']
        
        # Allocate from batches in expiry order
        for batch in valid_stock:
            if needed <= 0:
                break
                
            batch_id = batch['batch_id']
            available = stock_remaining[batch_id]
            
            if available > 0:
                allocate_qty = min(needed, available)
                allocations.append({
                    'order_id': order_id,
                    'batch_id': batch_id,
                    'quantity': allocate_qty
                })
                stock_remaining[batch_id] -= allocate_qty
                needed -= allocate_qty
    
    return allocations, expired_items, total_wasted


def run_test_case(name: str, stock: List[Dict], orders: List[Dict], current_day: int):
    """Run a test case and print results."""
    print(f"\n=== {name} ===")
    print(f"Current day: {current_day}")
    print(f"Stock: {stock}")
    print(f"Orders: {orders}")
    
    allocations, expired, wasted = allocate_inventory(stock, orders, current_day)
    
    print(f"Allocations: {allocations}")
    if expired:
        print(f"Expired items: {expired}")
        print(f"Total wasted: {wasted}")
    
    # Verify total allocated matches orders (or stock if insufficient)
    total_allocated = sum(a['quantity'] for a in allocations)
    total_ordered = sum(o['quantity'] for o in orders)
    total_available = sum(s['quantity'] for s in stock if s['expiry_day'] >= current_day)
    
    print(f"Total ordered: {total_ordered}, Allocated: {total_allocated}, Available: {total_available}")


def main():
    """Run test cases demonstrating FEFO allocation."""
    
    # Test case 1: Basic FEFO allocation
    stock1 = [
        {'batch_id': 'B1', 'expiry_day': 10, 'quantity': 50},
        {'batch_id': 'B2', 'expiry_day': 5, 'quantity': 30},
        {'batch_id': 'B3', 'expiry_day': 15, 'quantity': 40},
    ]
    orders1 = [
        {'order_id': 'O1', 'quantity': 40},
        {'order_id': 'O2', 'quantity': 20},
    ]
    run_test_case("Basic FEFO", stock1, orders1, current_day=1)
    
    # Test case 2: Expiry-day case (items expiring today)
    stock2 = [
        {'batch_id': 'B1', 'expiry_day': 5, 'quantity': 20},
        {'batch_id': 'B2', 'expiry_day': 5, 'quantity': 30},
        {'batch_id': 'B3', 'expiry_day': 10, 'quantity': 25},
    ]
    orders2 = [
        {'order_id': 'O1', 'quantity': 40},
    ]
    run_test_case("Expiry-day items", stock2, orders2, current_day=5)
    
    # Test case 3: Stockout case (insufficient stock)
    stock3 = [
        {'batch_id': 'B1', 'expiry_day': 7, 'quantity': 15},
        {'batch_id': 'B2', 'expiry_day': 12, 'quantity': 20},
    ]
    orders3 = [
        {'order_id': 'O1', 'quantity': 50},
    ]
    run_test_case("Stockout case", stock3, orders3, current_day=1)
    
    # Test case 4: Already expired items
    stock4 = [
        {'batch_id': 'B1', 'expiry_day': 3, 'quantity': 25},
        {'batch_id': 'B2', 'expiry_day': 8, 'quantity': 35},
        {'batch_id': 'B3', 'expiry_day': 15, 'quantity': 20},
    ]
    orders4 = [
        {'order_id': 'O1', 'quantity': 30},
        {'order_id': 'O2', 'quantity': 15},
    ]
    run_test_case("Already expired items", stock4, orders4, current_day=5)
    
    # Test case 5: Multiple orders, complex FEFO
    stock5 = [
        {'batch_id': 'B1', 'expiry_day': 6, 'quantity': 10},
        {'batch_id': 'B2', 'expiry_day': 8, 'quantity': 25},
        {'batch_id': 'B3', 'expiry_day': 10, 'quantity': 15},
        {'batch_id': 'B4', 'expiry_day': 12, 'quantity': 30},
    ]
    orders5 = [
        {'order_id': 'O1', 'quantity': 20},
        {'order_id': 'O2', 'quantity': 25},
        {'order_id': 'O3', 'quantity': 10},
    ]
    run_test_case("Complex FEFO", stock5, orders5, current_day=1)
    
    print("\n=== All test cases completed ===")


if __name__ == "__main__":
    main()
