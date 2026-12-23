def merge_sort(arr, key=None):
    """
    Stable merge sort implementation supporting items comparable via __lt__ alone.
    """
    if len(arr) <= 1:
        return arr

    mid = len(arr) // 2
    left = merge_sort(arr[:mid], key=key)
    right = merge_sort(arr[mid:], key=key)

    return _merge(left, right, key=key)

def _merge(left, right, key=None):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        val_i = key(left[i]) if key else left[i]
        val_j = key(right[j]) if key else right[j]

        # Use strict < comparison instead of <= to avoid requiring __le__
        # If not (val_j < val_i), then val_i <= val_j (maintaining stability by preferring left on equality)
        if not (val_j < val_i):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])
    return result