"""Fit batches of 24 weighted observations with the pool-adjacent-violators algorithm."""

WINDOW = 24
WINDOWS = 12000
VALUES = (12, 11, 14, 8, 9, 16, 20, 13, 18, 22, 17, 10,
          23, 24, 21, 15, 19, 27, 28, 25, 32, 30, 26, 35)
WEIGHTS = (2, 1, 1, 3, 2, 4, 2, 1, 4, 1, 3, 2,
           1, 3, 2, 4, 1, 1, 2, 3, 2, 4, 3, 1)


def observations(seed):
    for position in range(WINDOW):
        # Read a different circular alignment of two prerecorded fixture arrays.
        value = VALUES[(seed + position) % WINDOW]
        weight = WEIGHTS[(seed // WINDOW + position) % WINDOW]
        yield value, weight


def fit(samples):
    blocks = []
    for value, weight in samples:
        blocks.append((value * weight, weight, 1))
        while len(blocks) > 1:
            left, right = blocks[-2:]
            if left[0] * right[1] <= right[0] * left[1]:
                break
            blocks[-2:] = [(left[0] + right[0], left[1] + right[1], left[2] + right[2])]
    return blocks


def signature(blocks):
    # Include lengths, weights and weighted sums so equality checks the partition.
    return sum(i * (s + 11 * w + 37 * n) for i, (s, w, n) in enumerate(blocks, 1))


def main():
    # The first two merges pool the first three observations.
    demo = [(4, 1), (2, 3), (2, 1), (6, 1)]
    expected = [(12, 5, 3), (6, 1, 1)]
    assert fit(demo) == expected
    print("Demo blocks (weighted sum, weight, length)")
    for total, weight, count in fit(demo):
        print(total, weight, count, sep="\n")
    checksum = 0
    for seed in range(WINDOWS):
        checksum += signature(fit(observations(seed)))
    print("Checksum")
    print(checksum)


if __name__ == "__main__":
    main()
