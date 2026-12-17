#!/usr/bin/env python3
"""N-Queens solution counter using bitmask backtracking.

Reference implementation for the `examples/nqueens_port.ltl` native port
(see BOUNTIES.md's "port any idiomatic Python/Go/Rust program" bounty).
"""
import sys
import time


def solve_nqueens(n: int) -> int:
    solutions = 0
    all_bits = (1 << n) - 1

    def backtrack(row_mask: int, ld_mask: int, rd_mask: int):
        nonlocal solutions
        if row_mask == all_bits:
            solutions += 1
            return

        available = all_bits & ~(row_mask | ld_mask | rd_mask)
        while available:
            bit = available & -available
            available ^= bit
            backtrack(row_mask | bit, (ld_mask | bit) << 1, (rd_mask | bit) >> 1)

    backtrack(0, 0, 0)
    return solutions


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 13
    start = time.time()
    result = solve_nqueens(n)
    elapsed = time.time() - start
    print(f"N={n} solutions: {result} in {elapsed:.4f}s")
