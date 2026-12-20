"""Cut identical batik panels starting at motif boundaries, in centimetres."""

PANEL = 137
REPEAT = 32
ROLLS = 100_000


def cut_roll(length, phase):
    """Return panel count, trim and tail for a roll starting mid-motif."""
    remaining = length
    panels = 0
    trim = 0
    while remaining >= PANEL:
        skip = (-phase) % REPEAT
        if skip + PANEL > remaining:
            break

        remaining -= skip + PANEL
        trim += skip
        panels += 1
        phase = PANEL % REPEAT

    return panels, trim, remaining


def inventory(count):
    """Generate reproducible rolls with varying lengths and starting phases."""
    for index in range(count):
        length = 800 + (index * 73) % 1701
        phase = (index * 13) % REPEAT
        yield length, phase


def main():
    panels = 0
    trim = 0
    tails = 0
    for length, phase in inventory(ROLLS):
        made, waste, tail = cut_roll(length, phase)
        panels += made
        trim += waste
        tails += tail

    print(panels)
    print(trim)
    print(tails)


if __name__ == "__main__":
    main()
