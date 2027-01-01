"""Minimum storage for a periodic, lossless reservoir, in whole units."""


def storage(inflows, demand):
    """Return -1 when mean inflow cannot meet demand."""
    deficit = 0
    peak = 0
    balance = 0
    for cycle in range(2):
        for inflow in inflows:
            delta = demand - inflow
            balance += delta
            deficit += delta
            if deficit < 0:
                deficit = 0
            if deficit > peak:
                peak = deficit
        if balance > 0:
            return -1
    return peak


def scenario(seed):
    """Generate one year of reproducible daily readings."""
    values = []
    for _ in range(365):
        seed = (seed * 25173 + 13849) % 65536
        values.append(seed % 101)
    return values


def benchmark():
    total = 0
    for seed in range(4096):
        values = scenario(seed)
        demand = 45 + seed % 8
        total += storage(values, demand)
    return total


def main():
    assert storage([1, 8, 2, 1], 3) == 5
    assert storage([2, 3], 3) == -1
    assert storage([3], 3) == 0
    assert storage([0, 9, 0], 3) == 6
    assert storage([0, 0], 0) == 0
    print(benchmark())


if __name__ == "__main__":
    main()
