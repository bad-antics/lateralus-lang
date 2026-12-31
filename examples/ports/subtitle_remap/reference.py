"""Remap subtitle cues after silent-section cuts (reference).

Raw cuts are merged first.  Each cue endpoint is then shifted back by
the total deleted time before it, and cues lying entirely inside a
merged cut are dropped.  Cues and cuts are deterministic, so this
reference and the compiled Lateralus port (``port.ltl``) run on
identical inputs and must print identical boundaries.
"""

RAW_CUTS = [
    (10000, 12000),
    (11500, 13000),
    (50000, 51000),
    (90000, 98000),
    (97000, 100000),
    (200000, 200500),
]
N_CUES = 1000
PRIME_MOD = 1000000007


def merged_cuts(cuts: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or touching ``[start, end)`` cuts (input sorted)."""
    merged: list[tuple[int, int]] = []
    for start, end in cuts:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def deleted_before(t: int, merged: list[tuple[int, int]]) -> int:
    """Total deleted milliseconds inside ``[0, t)``."""
    total = 0
    for start, end in merged:
        if start < t:
            total += min(end, t) - start
    return total


def inside_cut(start: int, end: int, merged: list[tuple[int, int]]) -> bool:
    """Return True when ``[start, end)`` lies inside one merged cut."""
    return any(s <= start and end <= e for s, e in merged)


def cue_at(i: int) -> tuple[int, int]:
    """Return the deterministic ``[start, end)`` subtitle cue ``i``."""
    start = i * 300 + (i * 37) % 120
    return start, start + 50 + (i * 91) % 400


def main() -> None:
    """Print remapped cue boundaries, then kept count and checksum."""
    merged = merged_cuts(RAW_CUTS)
    kept = 0
    checksum = 0
    for i in range(N_CUES):
        start, end = cue_at(i)
        if inside_cut(start, end, merged):
            continue
        mapped_start = start - deleted_before(start, merged)
        mapped_end = end - deleted_before(end, merged)
        print(mapped_start)
        print(mapped_end)
        kept += 1
        checksum = (checksum * 131 + mapped_start) % PRIME_MOD
        checksum = (checksum * 131 + mapped_end) % PRIME_MOD
    print(kept)
    print(checksum)


if __name__ == "__main__":
    main()
