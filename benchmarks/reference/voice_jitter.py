"""Fixed-delay voice playout with two possible arrivals per packet."""


def classify(first, second, deadline):
    """Return 0 for playable, 1 for late and 2 for missing."""
    if first < 0:
        earliest = second
    elif second < 0:
        earliest = first
    else:
        earliest = min(first, second)
    if earliest < 0:
        return 2
    return int(earliest > deadline)


def simulate(count, delay, seed):
    """Generate deterministic arrival timestamps in milliseconds."""
    state = seed
    good = late = missing = 0
    gap = longest = 0
    for i in range(count):
        sent = 20 * i
        state = (state * 173 + 41) % 65521
        first = sent + state % 100 if state % 17 else -1
        second = -1 if state % 7 else sent + state % 83

        status = classify(first, second, sent + delay)
        if status == 0:
            good += 1
            gap = 0
        else:
            if status == 1:
                late += 1
            else:
                missing += 1
            gap += 1
            longest = max(longest, gap)

    return good, late, missing, longest


if __name__ == "__main__":
    for metric in simulate(1_000_000, 60, 42):
        print(metric)
