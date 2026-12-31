"""Minimize net fleet outlay with a twelve-year service limit."""

from collections.abc import Iterator

RESALE = (100, 78, 65, 55, 47, 40, 34, 29, 25, 21, 18, 15, 12)
LIMIT = len(RESALE) - 1


def optimize(age: int, years: int, price_hundreds: int, wear: int) -> tuple[int, int]:
    """Return net dollars and a replacement mask, with year zero in the low bit.
    Sell the vehicle at the horizon. At equal cost, keep it this year.
    """
    value = [pct * price_hundreds for pct in RESALE]
    service = [500 + wear * a * a for a in range(LIMIT)]
    cost = [-v for v in value]
    plan = [0] * len(value)

    for _ in range(years):
        # A new vehicle will be one year old next year.
        buy = value[0] + service[0] + cost[1]
        replace_plan = 2 * plan[1] + 1
        # Ascending order leaves next year's age a+1 untouched until read.
        for a in range(LIMIT):
            keep = service[a] + cost[a + 1]
            trade = buy - value[a]
            if keep <= trade:
                cost[a] = keep
                plan[a] = 2 * plan[a + 1]
            else:
                cost[a] = trade
                plan[a] = replace_plan
        cost[LIMIT] = buy - value[LIMIT]
        plan[LIMIT] = replace_plan

    return cost[age], plan[age]


def fleet() -> Iterator[tuple[int, int, int, int]]:
    """Yield deterministic vehicles, including immediate terminal sales."""
    for i in range(16_384):
        age = i % 13
        years = i % 31
        price_hundreds = 180 + 73 * i % 421
        wear = 20 + 29 * i % 151
        yield age, years, price_hundreds, wear


if __name__ == "__main__":
    for vehicle in fleet():
        print(*optimize(*vehicle), sep="\n")
