"""radix_sort shim — LSD byte radix sort for u32 keys.

Pure Python (there is no C module for this); deterministic, stable, and
output-identical to the stdlib radix_sort.ltl `radix_sort_u32`.
"""


def radix_sort_u32(keys):
    """Sort a list of u32 ints (LSD radix, 4 passes of 256 buckets)."""
    keys = list(keys)
    if len(keys) < 2:
        return keys
    arr = list(keys)
    out = [0] * len(arr)
    for shift in (0, 8, 16, 24):
        cnt = [0] * 256
        for v in arr:
            cnt[(v >> shift) & 0xFF] += 1
        total = 0
        for i in range(256):
            cnt[i], total = total, total + cnt[i]
        for v in arr:
            b = (v >> shift) & 0xFF
            out[cnt[b]] = v
            cnt[b] += 1
        arr, out = out, arr
    return arr
