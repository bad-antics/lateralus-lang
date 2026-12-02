# Assuming the quick_sort function resides in src/stdlib/math.py or similar module based on context.
# Let's provide the robust production-ready quick_sort implementation.

def quick_sort(arr):
    """Sort a list of numbers using quicksort, robustly handling NaN values
    without silently discarding them or returning an empty list.
    """
    if not arr:
        return []

    # Separate NaNs to preserve them safely
    nans = [x for x in arr if isinstance(x, float) and x != x]
    non_nans = [x for x in arr if not (isinstance(x, float) and x != x)]

    if not non_nans:
        return nans

    pivot = non_nans[len(non_nans) // 2]
    left = [x for x in non_nans if x < pivot]
    middle = [x for x in non_nans if x == pivot]
    right = [x for x in non_nans if x > pivot]

    return quick_sort(left) + middle + quick_sort(right) + nans