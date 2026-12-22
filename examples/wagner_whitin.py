"""Wagner–Whitin dynamic program for uncapacitated lot sizing."""


def minimum_cost(demand: list[int], setup_cost: float, holding_cost: float) -> float:
    """Return minimum cost for non-negative demand and costs.

    Prefix sums give O(n^2) time and O(n) auxiliary space.
    """
    if setup_cost < 0 or holding_cost < 0 or any(day < 0 for day in demand):
        raise ValueError("costs and demand must be non-negative")

    n = len(demand)
    prefix_demand = [0] * (n + 1)
    prefix_weighted = [0] * (n + 1)
    for day, quantity in enumerate(demand):
        prefix_demand[day + 1] = prefix_demand[day] + quantity
        prefix_weighted[day + 1] = prefix_weighted[day] + day * quantity

    best = [0.0] * (n + 1)
    best[0] = 0.0
    for end in range(1, n + 1):
        if demand[end - 1] == 0:
            best[end] = best[end - 1]
        else:
            # Ordering only today's demand is always feasible and provides a
            # finite upper bound even when valid costs exceed float sentinels.
            best[end] = best[end - 1] + setup_cost
        for start in range(end):
            quantity = prefix_demand[end] - prefix_demand[start]
            if quantity == 0:
                continue
            held_unit_days = (
                prefix_weighted[end]
                - prefix_weighted[start]
                - start * quantity
            )
            candidate = best[start] + setup_cost + holding_cost * held_unit_days
            best[end] = min(best[end], candidate)
    return best[n]


def benchmark_demand(periods: int) -> list[int]:
    """Create deterministic demand with gaps for a repeatable local benchmark."""
    return [0 if day % 4 == 0 else (day * 7 + 3) % 11 + 1 for day in range(periods)]


if __name__ == "__main__":
    print(minimum_cost([1, 0, 2], setup_cost=8, holding_cost=1))
    print(minimum_cost([1, 0, 2], setup_cost=8, holding_cost=3))
    demand = benchmark_demand(250)
    print(sum(minimum_cost(demand, setup_cost=8, holding_cost=1) for _ in range(50)))
