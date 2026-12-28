"""Estimate half-drop wallpaper bought, trimmed and left on the rolls."""


def plan(strips: int, roll: int, height: int, repeat: int) -> tuple[int, int, int]:
    """Use whole millimetres. Return rolls, alignment trim and unused tails."""
    if strips < 0 or roll <= 0 or height <= 0 or repeat <= 0 or repeat % 2:
        return -1, -1, -1
    if strips == 0:
        return 0, 0, 0

    half = repeat // 2
    if height > roll or (strips > 1 and half + height > roll):
        return -1, -1, -1

    rolls = 1
    used = 0
    trim = 0
    tails = 0
    for index in range(strips):
        # Keep the hanging order, even when a strip needs a fresh roll.
        phase = half if index % 2 else 0
        skip = (phase - used) % repeat
        if used + skip + height > roll:
            tails += roll - used
            rolls += 1
            used = 0
            skip = phase
        trim += skip
        used += skip + height

    return rolls, trim, tails + roll - used


def main() -> None:
    cases = [
        (0, 10000, 2350, 640),        # No strips
        (1, 2500, 2500, 600),         # Exact fit
        (2, 5000, 2450, 600),         # Alignment forces a new roll
        (2, 2550, 2450, 600),         # Second strip cannot fit
        (3, 10000, 2350, 640),        # Alternating offsets
        (4, 10000, 2350, 640),        # First strip on roll two is offset
        (1_000_002, 10000, 2350, 640),
    ]
    for case in cases:
        for metric in plan(*case):
            print(metric)


if __name__ == "__main__":
    main()
