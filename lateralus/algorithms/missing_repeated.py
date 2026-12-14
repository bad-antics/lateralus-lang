"""
Algorithm to detect a missing and a repeated order ID in constant space.
Given an expected range of IDs from 1 to N, finds the unique missing ID
and the unique repeated ID using difference of sums and squared sums.
"""

def find_missing_and_repeated(arr: list[int], n: int) -> tuple[int, int]:
    """
    Given a list `arr` representing a permutation/sequence of integers from 1 to n
    with one element missing and one element repeated, returns a tuple of (missing, repeated).
    
    Example:
        arr = [4, 1, 5, 2, 4], n = 5
        Returns: (3, 4)
    """
    # Expected sum: n * (n + 1) / 2
    # Expected sum of squares: n * (n + 1) * (2n + 1) / 6
    expected_sum = n * (n + 1) // 2
    expected_sq_sum = n * (n + 1) * (2 * n + 1) // 6

    actual_sum = sum(arr)
    actual_sq_sum = sum(x * x for x in arr)

    # Let missing be M and repeated be R.
    # actual_sum - expected_sum = R - M
    # actual_sq_sum - expected_sq_sum = R^2 - M^2 = (R - M)(R + M)
    diff = actual_sum - expected_sum