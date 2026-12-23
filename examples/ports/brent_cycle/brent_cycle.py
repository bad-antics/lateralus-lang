"""Brent's cycle detection algorithm over modular quadratic maps.

For a sequence x_{n+1} = (x_n^2 + c) mod m starting at x_0, finds:
  - lam: the cycle length (period)
  - mu:  the index where the cycle begins (tail length)

All moduli are chosen so (m - 1)^2 + c fits safely inside signed 64-bit
integers, matching the C99 backend exactly.
"""


def step(x: int, c: int, m: int) -> int:
    return (x * x + c) % m


def brent_cycle(x0: int, c: int, m: int) -> tuple[int, int]:
    """Return (cycle_length, tail_length) using Brent's algorithm."""
    power = 1
    lam = 1
    tortoise = x0
    hare = step(x0, c, m)

    while tortoise != hare:
        if power == lam:
            tortoise = hare
            power = power * 2
            lam = 0
        hare = step(hare, c, m)
        lam = lam + 1

    tortoise = x0
    hare = x0
    i = 0
    while i < lam:
        hare = step(hare, c, m)
        i = i + 1

    mu = 0
    while tortoise != hare:
        tortoise = step(tortoise, c, m)
        hare = step(hare, c, m)
        mu = mu + 1

    return lam, mu


def main() -> None:
    total_lam = 0
    total_mu = 0
    checksum = 0

    # Sweep 4000 distinct (m, c, x0) parameter triples using large moduli
    # so the combined runtime exercises millions of modular squarings.
    m = 1000003
    k = 0
    while k < 4000:
        cur_m = m + k * 97
        c = (k % 17) + 1
        x0 = (k * 31 + 7) % cur_m
        lam, mu = brent_cycle(x0, c, cur_m)
        total_lam = total_lam + lam
        total_mu = total_mu + mu
        checksum = (checksum * 131 + lam * 7 + mu * 13) % 1000000007
        k = k + 1

    print(total_lam)
    print(total_mu)
    print(checksum)


if __name__ == "__main__":
    main()
