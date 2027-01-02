"""Measure fresh filament from relative moves of a single extruder.

Input and output use signed hundredths of a millimetre.
The extruder starts primed and its position is never reset during a run.

    python3 benchmarks/reference/filament.py
    lateralus c benchmarks/src/filament.ltl -o filament.c
    cc -std=c99 -O2 filament.c -lm -o filament
    ./filament
"""

from collections.abc import Iterable


def measure(moves: Iterable[int]) -> tuple[int, int]:
    """Count only forward travel beyond the length needed to restore a retraction."""
    fresh = retracted = 0
    for delta in moves:
        extra = delta - retracted
        if extra > 0:
            fresh += extra
            retracted = 0
        else:
            retracted = -extra
    return fresh, retracted


def move_at(index: int) -> int:
    """Generate a path with variable extrusion and a split recovery."""
    phase = index % 5
    if phase == 0:
        return 100 + index % 83
    if phase == 1:
        return -30 - (index - 1) % 17
    if phase == 2:
        return 10
    if phase == 3:
        return 25
    return -20


def main() -> None:
    """Print fresh and still-retracted lengths after one million moves, one per line."""
    fresh, retracted = measure(map(move_at, range(1_000_000)))
    print(fresh)
    print(retracted)


if __name__ == "__main__":
    main()
