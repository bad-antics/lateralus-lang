"""Model one print head using synthetic heat units, not device settings."""

CAPACITY = 600
COOLING = 96


def dark_dots(row):
    """Repeat a 128-row receipt with a dense image and a blank margin."""
    line = row % 128
    if line < 88:
        return (row * 37) % 145
    if line < 112:
        return 256 + (row * 13) % 129
    return 0


def idle_ticks(heat, dots):
    """Wait just long enough to fit the next row into the heat budget."""
    excess = heat + dots - CAPACITY
    if excess <= 0:
        return 0
    return (excess + COOLING - 1) // COOLING


def simulate(rows):
    """Return stalled rows, idle ticks, peak heat and remaining heat."""
    heat = 0
    stalls = 0
    idle = 0
    peak = 0
    for row in range(rows):
        dots = dark_dots(row)
        wait = idle_ticks(heat, dots)
        if wait:
            stalls += 1
            idle += wait
        heat += dots - wait * COOLING
        peak = max(peak, heat)
        # Each printed row also gets one normal cooling tick.
        heat = max(0, heat - COOLING)
    return stalls, idle, peak, heat


def main():
    for value in simulate(1_000_000):
        print(value)


if __name__ == "__main__":
    main()
