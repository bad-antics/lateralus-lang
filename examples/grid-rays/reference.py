"""Trace deterministic integer grid rays for a native-port benchmark.

Coordinates are bounded to [-64, 63]; both endpoints enter the checksum.
"""

MOD = 1_000_000_007


def ray_checksum(x0: int, y0: int, x1: int, y1: int) -> int:
    """Return the checksum of the classic all-octants Bresenham walk."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    error = dx + dy
    total = 0
    while True:
        total = (total + (x0 + 64) * 257 + y0 + 64) % MOD
        if x0 == x1 and y0 == y1:
            return total
        twice = 2 * error
        if twice >= dy:
            error += dy
            x0 += sx
        if twice <= dx:
            error += dx
            y0 += sy


def workload(count: int) -> int:
    """Trace count rays from a bounded, deterministic 16-bit LCG."""
    state, total = 7, 0
    for _ in range(count):
        state = (state * 25173 + 13849) % 65536
        x0 = (state >> 9) - 64
        state = (state * 25173 + 13849) % 65536
        y0 = (state >> 9) - 64
        state = (state * 25173 + 13849) % 65536
        x1 = (state >> 9) - 64
        state = (state * 25173 + 13849) % 65536
        y1 = (state >> 9) - 64
        total = (total + ray_checksum(x0, y0, x1, y1)) % MOD
    return total


def main() -> None:
    print(workload(10_000))


if __name__ == "__main__":
    main()
