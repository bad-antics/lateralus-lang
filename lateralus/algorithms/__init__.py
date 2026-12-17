"""
Algorithms module for Lateralus standard library and runtime.
"""

def min_cartons(order: int, carton_sizes: list[int]) -> int | None:
    """
    Find the minimum number of cartons required to fulfill an exact order.
    Returns None if the exact order cannot be fulfilled.
    
    Parameters:
    - order: int, the exact quantity to pack.
    - carton_sizes: list[int], available carton sizes (e.g., [1, 6, 10]).
    """
    if order < 0:
        return None
    if order == 0:
        return 0

    # DP array to store minimum cartons for each quantity up to 'order'
    dp = [float('inf')] * (order + 1)
    dp[0] = 0

    for i in range(1, order + 1):
        for size in carton_sizes:
            if i - size >= 0 and dp[i - size] != float('inf'):
                dp[i] = min(dp[i], dp[i - size] + 1)

    return dp[order] if dp[order] != float('inf') else None