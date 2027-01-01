"""Truck detention example. Times are absolute minutes on one timeline."""

FREE_MINUTES = 60
BLOCK_MINUTES = 15


def blocks(arrival, appointment, departure):
    """Charge each started block after the grace period, excluding early time."""
    start = max(arrival, appointment)
    billable = max(0, departure - start - FREE_MINUTES)
    return (billable + BLOCK_MINUTES - 1) // BLOCK_MINUTES


def checks():
    """Exercise both sides of the grace and rounding boundaries."""
    cases = [
        (470, 480, 539, 0),
        (470, 480, 540, 0),
        (470, 480, 541, 1),
        (490, 480, 565, 1),
        (490, 480, 566, 2),
        (1430, 1420, 1506, 2),  # next day at 01:06
    ]
    for arrival, appointment, departure, expected in cases:
        actual = blocks(arrival, appointment, departure)
        if actual != expected:
            raise AssertionError((arrival, appointment, departure, actual))


def report():
    """Cross every arrival offset with dwell times from 0 through 240 minutes."""
    visits = charged = total = 0
    appointment = 480
    for offset in range(-60, 61):
        arrival = appointment + offset
        for dwell in range(241):
            count = blocks(arrival, appointment, arrival + dwell)
            visits += 1
            if count:
                charged += 1
            total += count
    return visits, charged, total


def main():
    checks()
    for value in report():
        print(value)


if __name__ == "__main__":
    main()
