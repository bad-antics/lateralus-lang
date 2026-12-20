"""
Largest All-Ones Square in a Binary Grid
=========================================

Find the largest square submatrix containing only 1s in a binary grid.
Returns (side_length, row, col) where (row, col) is the top-left corner.
Ties are broken in row-major order (first by row, then by column).

This is a classic dynamic programming problem. The rolling-row optimization
uses O(cols) space instead of O(rows*cols).

Algorithm:
  dp[j] = side length of largest square with bottom-right corner at (i, j)
  
  For each cell (i, j):
    if grid[i][j] == 0: dp[j] = 0
    else: dp[j] = min(dp[j], dp[j-1], prev_dp[j-1]) + 1
  
  where prev_dp is the previous row's dp values.
"""


def largest_square(grid: list[list[int]]) -> tuple[int, int, int]:
    """
    Find the largest square of all 1s in a binary grid.
    
    Args:
        grid: 2D list of 0s and 1s
        
    Returns:
        (side_length, row, col) where (row, col) is top-left corner
        Returns (0, -1, -1) if grid is empty or contains no 1s
    """
    if not grid or not grid[0]:
        return (0, -1, -1)
    
    rows = len(grid)
    cols = len(grid[0])
    
    # Rolling row DP: only need current and previous row
    prev_dp = [0] * cols
    curr_dp = [0] * cols
    
    max_side = 0
    max_row = -1
    max_col = -1
    
    for i in range(rows):
        for j in range(cols):
            if grid[i][j] == 0:
                curr_dp[j] = 0
            else:
                if i == 0 or j == 0:
                    # First row or first column
                    curr_dp[j] = 1
                else:
                    # DP recurrence: min of top, left, top-left + 1
                    curr_dp[j] = min(prev_dp[j], curr_dp[j-1], prev_dp[j-1]) + 1
                
                # Update maximum (row-major order tie-breaking)
                if curr_dp[j] > max_side:
                    max_side = curr_dp[j]
                    # Top-left corner is (i - side + 1, j - side + 1)
                    max_row = i - max_side + 1
                    max_col = j - max_side + 1
        
        # Roll the rows
        prev_dp = curr_dp[:]
    
    return (max_side, max_row, max_col)


def brute_force_largest_square(grid: list[list[int]]) -> tuple[int, int, int]:
    """
    Brute force O(n^3) implementation for testing correctness.
    Checks all possible squares starting from each position.
    """
    if not grid or not grid[0]:
        return (0, -1, -1)
    
    rows = len(grid)
    cols = len(grid[0])
    
    max_side = 0
    max_row = -1
    max_col = -1
    
    # Try all possible top-left corners
    for i in range(rows):
        for j in range(cols):
            # Try all possible square sizes from this corner
            max_possible = min(rows - i, cols - j)
            for side in range(1, max_possible + 1):
                # Check if this square is all 1s
                all_ones = True
                for di in range(side):
                    for dj in range(side):
                        if grid[i + di][j + dj] == 0:
                            all_ones = False
                            break
                    if not all_ones:
                        break
                
                if all_ones and side > max_side:
                    max_side = side
                    max_row = i
                    max_col = j
    
    return (max_side, max_row, max_col)


def generate_deterministic_grid(rows: int, cols: int, seed: int = 42) -> list[list[int]]:
    """
    Generate a deterministic binary grid for benchmarking.
    Uses a simple pseudo-random number generator.
    """
    grid = []
    state = seed
    for i in range(rows):
        row = []
        for j in range(cols):
            # Simple LCG: state = (state * 1103515245 + 12345) % 2^31
            state = (state * 1103515245 + 12345) & 0x7FFFFFFF
            # ~60% ones for interesting test cases
            row.append(1 if (state % 10) < 6 else 0)
        grid.append(row)
    return grid


if __name__ == "__main__":
    # Small test cases
    test_cases = [
        ([
            [1, 0, 1, 0, 0],
            [1, 0, 1, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 0, 0, 1, 0]
        ], (3, 1, 2)),
        ([
            [0, 1],
            [1, 0]
        ], (1, 0, 1)),
        ([
            [0]
        ], (0, -1, -1)),
        ([
            [1, 1],
            [1, 1]
        ], (2, 0, 0))
    ]
    
    print("Test cases:")
    for grid, expected in test_cases:
        result = largest_square(grid)
        status = "✓" if result == expected else "✗"
        print(f"{status} {result} (expected {expected})")
    
    # Benchmark
    print("\nBenchmark (1000x1000 grid):")
    grid = generate_deterministic_grid(1000, 1000)
    result = largest_square(grid)
    print(f"Result: side={result[0]}, top-left=({result[1]}, {result[2]})")
