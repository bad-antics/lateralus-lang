"""Parking meter rounding benchmark - Python reference implementation.

Demonstrates how rounding each parking stay up to billing blocks produces
a different total than rounding the pooled sum. For stays of 1, 14, 15,
and 16 minutes with 15-minute billing blocks:
  - Per-stay: ceil(1/15) + ceil(14/15) + ceil(15/15) + ceil(16/15) = 1+1+1+2 = 5 blocks
  - Pooled: ceil((1+14+15+16)/15) = ceil(46/15) = 4 blocks
"""
import math


def ceil_div(a: int, b: int) -> int:
    """Integer ceiling division."""
    return (a + b - 1) // b


def per_stay_blocks_4(s1: int, s2: int, s3: int, s4: int, block: int) -> int:
    """Round each of 4 stays up to billing blocks and sum."""
    return (ceil_div(s1, block) + ceil_div(s2, block) + 
            ceil_div(s3, block) + ceil_div(s4, block))


def pooled_blocks_4(s1: int, s2: int, s3: int, s4: int, block: int) -> int:
    """Sum 4 stays, then round up to billing blocks once."""
    return ceil_div(s1 + s2 + s3 + s4, block)


if __name__ == "__main__":
    # Small example from the issue: stays of 1, 14, 15, and 16 minutes
    # with 15-minute billing blocks
    per_stay = per_stay_blocks_4(1, 14, 15, 16, 15)
    pooled = pooled_blocks_4(1, 14, 15, 16, 15)
    print(per_stay)
    print(pooled)
    print(per_stay - pooled)
    
    # Larger dataset where all stays are exact multiples of block size
    # This demonstrates when per-stay and pooled give equal totals
    per_stay2 = per_stay_blocks_4(15, 30, 45, 60, 15)
    pooled2 = pooled_blocks_4(15, 30, 45, 60, 15)
    print(per_stay2)
    print(pooled2)
    print(per_stay2 - pooled2)
