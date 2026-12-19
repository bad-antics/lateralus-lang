#!/usr/bin/env python3
"""
Python port: largest all-ones square in a binary grid
Bounty implementation for Issue #2434 / BOUNTIES.md.
"""

def largest_square_of_ones(grid):
    """
    Finds the largest square of 1s in a binary grid using a rolling-row dynamic program.
    
    Args:
        grid: List of lists containing 0s and 1s.
        
    Returns:
        A tuple: (max_side, top_left_row, top_left_col)
        Returns (0, -1, -1) if no square is found or grid is empty.
    """
    if not grid or not grid[0]:
        return (0, -1, -1)
        
    rows = len(grid)
    cols = len(grid[0])
    
    max_side = 0
    best_r = -1
    best_c = -1
    
    # dp[j] stores the size of the largest square ending at the current row, column j
    dp = [0] * cols
    
    for r in range(rows):
        new_dp = [0] * cols
        for c in range(cols):
            if grid[r][c] == 1:
                if r == 0 or c == 0:
                    new_dp[c] = 1
                else:
                    new_dp[c] = min(dp[c], dp[c - 1], new_dp[c - 1]) + 1
                
                # Check if we found a strictly larger square, or equal size at an earlier row-major position
                if new_dp[c] > max_side:
                    max_side = new_dp[c]
                    best_r = r - max_side + 1
                    best_c = c - max_side + 1
                elif new_dp[c] == max_side and max_side > 0:
                    current_r = r - max_side + 1
                    current_c = c - max_side + 1
                    if current_r < best_r or (current_r == best_r and current_c < best_c):
                        best_r = current_r
                        best_c = current_c
        dp = new_dp
        
    if max_side == 0:
        return (0, -1, -1)
        
    return (max_side, best_r, best_c)

if __name__ == "__main__":
    sample_grid = [
        [0, 1, 1, 0, 1],
        [1, 1, 1, 1, 0],
        [0, 1, 1, 1, 1],
        [0, 1, 1, 1, 1],
        [0, 0, 0, 1, 1]
    ]
    side, r, c = largest_square_of_ones(sample_grid)
    print(f"Largest square: side={side}, top_left=({r}, {c})")