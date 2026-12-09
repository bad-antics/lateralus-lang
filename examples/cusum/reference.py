"""Detect sensor drift with a two-sided integer CUSUM."""


def deviations(count):
    """Repeatable sensor noise with short positive and negative shifts."""
    state = 17
    for index in range(count):
        state = (25173 * state + 13849) % 65521
        deviation = state % 5 - 2
        phase = index % 256
        if 64 <= phase < 96:
            deviation += 4
        elif 176 <= phase < 208:
            deviation -= 4
        yield deviation


def monitor(readings, allowance=1, threshold=6):
    """Return up/down alarm counts and a signed checksum of alarm positions.

    Readings are integer deviations from the process target. Each alarm
    resets its own accumulator so a sustained shift can trigger again.
    """
    if allowance < 0 or threshold <= 0:
        raise ValueError("allowance must be nonnegative and threshold positive")
    high = low = 0
    up = down = checksum = 0
    for position, deviation in enumerate(readings, start=1):
        high = max(0, high + deviation - allowance)
        low = max(0, low - deviation - allowance)
        if high >= threshold:
            up += 1
            checksum += position
            high = 0
        if low >= threshold:
            down += 1
            checksum -= position
            low = 0
    return up, down, checksum


def main():
    fixture = [1, -1, 3, 3, 3, 0, -3, -3, -3]
    for readings in (fixture, deviations(2_000_000)):
        for value in monitor(readings):
            print(value)


if __name__ == "__main__":
    main()
