#!/usr/bin/env python3
"""
Mixed-row pallet loading reference implementation and Lateralus port.
Optimizes a single layer of straight rows, each with a uniform orientation,
to find the maximum number of cartons that fit on a pallet.
"""

import time
from typing import Tuple, List, Optional

def max_cartons_mixed(pallet_w: int, pallet_h: int, carton_w: int, carton_h: int) -> int:
    """
    Calculate the maximum number of cartons of size (carton_w x carton_h)
    that can fit on a pallet of size (pallet_w x pallet_h) using mixed-row loading.
    
    Orientation 0: carton dimensions (carton_w, carton_h)
    Orientation 1: carton dimensions (carton_h, carton_w) (rotated 90 degrees)
    """
    max_count = 0

    # Try both base orientations for the first set of rows
    for w_curr, h_curr, w_alt, h_alt in [
        (carton_w, carton_h, carton_h, carton_w),
        (carton_h, carton_w, carton_w, carton_h)
    ]:
        if w_curr > pallet_w or h_curr > pallet_h:
            continue

        max_rows_orient1 = pallet_h // h_curr
        for r1 in range(1, max_rows_orient1 + 1):
            used_h = r1 * h_curr
            remaining_h = pallet_h - used_h
            
            cols_r1 = pallet_w // w_curr
            count_r1 = r1 * cols_r1

            # Fill remaining height with alternate orientation rows
            count_r2 = 0
            if remaining_h >= h_alt:
                r2 = remaining_h // h_alt
                cols_r2 = pallet_w // w_alt
                count_r2 = r2 * cols_r2

            total = count_r1 + count_r2
            if total > max_count:
                max_count = total

    return max_count


LATERALUS_PORT_SOURCE = """---
--- Mixed-row pallet loading optimization in Lateralus
---

fn max_cartons_mixed(pallet_w: int, pallet_h: int, carton_w: int, carton_h: int) -> int {
    let mut max_count = 0

    let orientations = [
        (carton_w, carton_h, carton_h, carton_w),
        (carton_h, carton_w, carton_w, carton_h)
    ]

    for orient in orientations {
        let w_curr = orient.0
        let h_curr = orient.1
        let w_alt = orient.2
        let h_alt = orient.3

        if w_curr <= pallet_w and h_curr <= pallet_h {
            let max_rows_orient1 = pallet_h / h_curr
            let mut r1 = 1
            while r1 <= max_rows_orient1 {
                let used_h = r1 * h_curr
                let remaining_h = pallet_h - used_h
                let cols_r1 = pallet_w / w_curr
                let count_r1 = r1 * cols_r1

                let mut count_r2 = 0
                if remaining_h >= h_alt {
                    let r2 = remaining_h / h_alt
                    let cols_r2 = pallet_w / w_alt
                    count_r2 = r2 * cols_r2
                }

                let total = count_r1 + count_r2
                if total > max_count {
                    max_count = total
                }
                r1 = r1 + 1
            }
        }
    }

    return max_count
}
"""


def test_pallet_loading():
    # Test case from issue description: 120 x 100 pallet, 40 x 30 cartons
    # Orientation 1: 40x30 -> 3 cols (120/40), 3 rows (100/30 = 90h) -> 9 cartons
    # Orientation 2: 30x40 -> 4 cols (120/30), 2 rows (100/40 = 80h) -> 8 cartons
    # Mixed: Two 30-deep rows of 4 (30x40) + One 40-deep row of 3 (40x30) -> 8 + 3 = 10 cartons? 
    # Wait, let's verify height: Two 40-height rows = 80, remaining 20 (< 30). 
    # Or Three 30-height rows = 90, remaining 10 (< 40).
    # Let's run the implementation to verify exact counts.
    
    p_w, p_h = 120, 100
    c_w, c_h = 40, 30
    res = max_cartons_mixed(p_w, p_h, c_w, c_h)
    print(f"Pallet {p_w}x{p_h}, carton {c_w}x{c_h} -> Max cartons: {res}")
    assert res >= 9, f"Expected at least 9 cartons, got {res}"

    # Exact fit test
    assert max_cartons_mixed(100, 100, 10, 10) == 100

    # Oversized carton test
    assert max_cartons_mixed(50, 50, 60, 60) == 0

    # Unused edge space test
    assert max_cartons_mixed(100, 100, 45, 45) == 4

    print("All Python reference tests passed successfully.")


if __name__ == "__main__":
    test_pallet_loading()
    
    # Benchmark simulation
    start_time = time.perf_counter()
    for _ in range(10000):
        max_cartons_mixed(120, 100, 40, 30)
    duration = time.perf_counter() - start_time
    print(f"Python reference 10,000 iterations wall time: {duration:.6f}s")