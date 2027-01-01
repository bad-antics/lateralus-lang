"""Detect sustained quiet intervals in mono PCM audio (reference).

Samples are generated deterministically by ``sample_at`` so the Python
reference and the compiled Lateralus port (``port.ltl``) run on identical
inputs.  A sample counts as quiet when ``abs(sample) < THRESHOLD``; only
runs of at least ``MIN_LEN`` quiet samples are reported, with exact
``[start, end)`` boundaries.
"""

THRESHOLD = 100
MIN_LEN = 1000
N_SAMPLES = 1000000
PRIME_MOD = 1000000007


def sample_at(i: int) -> int:
    """Return the deterministic mono PCM sample at index ``i``."""
    if (10000 <= i < 12000) or (50000 <= i < 50800) or (90000 <= i < 98000):
        return (i * 31) % 61 - 30
    if (150000 <= i < 150300) or (180000 <= i < 199000):
        return (i * 31) % 61 - 30
    return 800 + (i * 17) % 400


def find_silence(n: int, threshold: int, min_len: int) -> list[tuple[int, int]]:
    """Return ``[start, end)`` runs of ``>= min_len`` quiet samples."""
    intervals: list[tuple[int, int]] = []
    run_start = -1
    for i in range(n):
        quiet = abs(sample_at(i)) < threshold
        if quiet and run_start < 0:
            run_start = i
        elif not quiet and run_start >= 0:
            if i - run_start >= min_len:
                intervals.append((run_start, i))
            run_start = -1
    if run_start >= 0 and n - run_start >= min_len:
        intervals.append((run_start, n))
    return intervals


def main() -> None:
    """Print each interval boundary, then the count and a checksum."""
    intervals = find_silence(N_SAMPLES, THRESHOLD, MIN_LEN)
    checksum = 0
    for start, end in intervals:
        print(start)
        print(end)
        checksum = (checksum * 131 + start) % PRIME_MOD
        checksum = (checksum * 131 + end) % PRIME_MOD
    print(len(intervals))
    print(checksum)


if __name__ == "__main__":
    main()
