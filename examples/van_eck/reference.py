"""Profile Van Eck sequences for every pair of seven-bit starting values."""

WIDTH = 128
LENGTH = 128


def sequence(first, second, size):
    """Extend a two-term prefix using distances to previous occurrences."""
    if size < 2:
        raise ValueError("Both starting terms must fit")
    if not (0 <= first < WIDTH and 0 <= second < WIDTH):
        raise ValueError("Seeds must be seven-bit integers")

    # One-based positions leave zero available for unseen values.
    last = [0] * max(WIDTH, size)
    last[first] = 1
    yield first
    yield second
    value = second
    for position in range(2, size):
        previous = last[value]
        last[value] = position
        value = position - previous if previous else 0
        yield value


def profile(terms):
    """Count zeros, find the maximum and record the final term."""
    zeros = peak = tail = 0
    for tail in terms:
        if tail == 0:
            zeros += 1
        if tail > peak:
            peak = tail
    return zeros, peak, tail


def main():
    """Print the classic prefix, then aggregate all ordered seed pairs."""
    for term in sequence(0, 0, 16):
        print(term)

    zeros = peaks = tails = 0
    for first in range(WIDTH):
        for second in range(WIDTH):
            count, high, final = profile(sequence(first, second, LENGTH))
            zeros += count
            peaks += high
            tails += final
    print(zeros)
    print(peaks)
    print(tails)


if __name__ == "__main__":
    main()
