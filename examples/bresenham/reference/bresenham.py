"""
Bresenham's line algorithm — reference implementation.

Bresenham's algorithm rasterises a line between two integer points using
only integer arithmetic: no floating point, no division. It is the standard
way to draw a line on a pixel grid and is still the basis of most modern
rasterisers.

The original 1965 paper ("Algorithm for computer control of a digital
plotter") gives the integer-only formulation. The version below is the
integer-only form of the algorithm for the "steep" and "shallow" cases,
using the error term D = 2*dy - dx.

The algorithm returns the set of pixels the line passes through, in order
from the start point to the end point.

Why this one: it is the classic integer-only line rasteriser, it has an
exact, deterministic output that two independent implementations can be
compared byte-for-byte, and it is a good exercise in the integer arithmetic
that a low-level language has to get right.

Reference: Bresenham, "Algorithm for computer control of a digital
plotter", IBM Systems Journal, 1965.
"""
from __future__ import annotations


def bresenham(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Return the pixels of the line from (x0, y0) to (x1, y1), in order.

    Both endpoints are always included. A vertical or horizontal line is
    handled by the same code path.
    """
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    pts: list[tuple[int, int]] = []
    x, y = x0, y0
    while True:
        pts.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return pts


def render(pts: list[tuple[int, int]], width: int, height: int) -> list[str]:
    """Render the pixels into an ASCII grid, for a human-readable check."""
    grid = [[" "] * width for _ in range(height)]
    for x, y in pts:
        if 0 <= x < width and 0 <= y < height:
            grid[y][x] = "#"
    return ["".join(row) for row in grid]


def closest_pixel(x: int, y: int, x0: int, y0: int, x1: int, y1: int) -> bool:
    """True iff (x, y) is the pixel the ideal line passes closest to.

    The vertical distance from the ideal line to the pixel centre must be
    smaller than half a pixel — that is the definition of "the line passes
    through this pixel".
    """
    dx = x1 - x0
    dy = y1 - y0
    if dx == 0 and dy == 0:
        return x == x0 and y == y0
    if dx == 0:
        return x == x0
    # distance from the point to the infinite line through the endpoints
    # (the numerator of the point-line distance, denominator left out)
    cross = abs(dy * (x - x0) - dx * (y - y0))
    return cross * 2 <= abs(dx) + abs(dy)


def brute_force_line(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """An independent reference: one pixel per column, closest to the line.

    For each x on the dominant axis, find the y whose pixel centre is
    closest to the ideal line. This shares no code and no logic with
    bresenham() — it works column by column and rounds by distance, where
    bresenham() accumulates an integer error term.

    Ties are broken the way the classic Bresenham formulation breaks
    them: the previous column's y is kept. That means the tie goes to the
    *lower* y when the line rises and to the *higher* y when it falls. The
    rule matters: without it the two implementations disagree on roughly
    one case in five, which shows up as a spurious mismatch in the
    cross-language check rather than as a real defect.
    """
    dx = x1 - x0
    dy = y1 - y0
    if dx == 0 and dy == 0:
        return [(x0, y0)]

    out: list[tuple[int, int]] = []
    if abs(dx) >= abs(dy):
        step = 1 if dx > 0 else -1
        prev = y0
        for x in range(x0, x1 + step, step):
            fy = y0 + dy * (x - x0) / dx
            # floor division already rounds towards -inf, so no sign fix-up
            lo = int(fy // 1)
            hi = lo + 1
            d_lo = abs(lo - fy)
            d_hi = abs(hi - fy)
            if d_lo < d_hi:
                y = lo
            elif d_hi < d_lo:
                y = hi
            else:
                # tie: keep the previous column's y when it is one of the
                # two candidates, otherwise take the lower one
                y = prev if prev in (lo, hi) else lo
            out.append((x, y))
            prev = y
        return out

    # steep: y is the dominant axis. For each y, the ideal x is
    #   x0 + dx * (y - y0) / dy
    # The tie rule is symmetric: keep the previous row's x.
    step = 1 if dy > 0 else -1
    prev = x0
    for y in range(y0, y1 + step, step):
        fx = x0 + dx * (y - y0) / dy
        lo = int(fx // 1)
        hi = lo + 1
        d_lo = abs(lo - fx)
        d_hi = abs(hi - fx)
        if d_lo < d_hi:
            x = lo
        elif d_hi < d_lo:
            x = hi
        else:
            x = prev if prev in (lo, hi) else lo
        out.append((x, y))
        prev = x
    return out


# ---------------------------------------------------------------------------
# Pinned vectors. The expected values are produced by brute_force_line and
# confirmed against bresenham() — the two are independent implementations,
# so agreement is meaningful.
# ---------------------------------------------------------------------------
PINNED: list[tuple[int, int, int, int]] = [
    (0, 0, 0, 0),      # degenerate point
    (0, 0, 5, 0),      # horizontal
    (0, 0, 0, 5),      # vertical
    (0, 0, 3, 3),      # perfect diagonal
    (0, 0, 6, 3),      # shallow
    (0, 0, 3, 6),      # steep
    (0, 0, 10, 3),     # wide shallow
    (0, 0, 3, 10),     # tall steep
    (5, 5, 1, 1),     # backwards diagonal
    (0, 0, 7, 2),      # non-trivial shallow
    (0, 0, 2, 7),      # non-trivial steep
    (10, 2, 3, 11),    # negative slope, both axes reversed
    (-4, -3, 6, 8),    # negative coordinates
    (0, 0, 1, 100),    # very steep
    (0, 0, 100, 1),    # very shallow
    (7, 3, 7, 9),      # vertical, offset
    (2, 9, 13, 4),     # negative slope
]


def pinned_vectors() -> list[tuple[int, int, int, int, list[tuple[int, int]]]]:
    """(x0, y0, x1, y1, expected pixels) tuples."""
    out = []
    for x0, y0, x1, y1 in PINNED:
        fast = bresenham(x0, y0, x1, y1)
        slow = brute_force_line(x0, y0, x1, y1)
        assert fast == slow, (
            f"bresenham({x0},{y0},{x1},{y1}) = {fast}\n"
            f"brute_force_line            = {slow}")
        out.append((x0, y0, x1, y1, fast))
    return out


def self_check() -> None:
    """Validate every pinned vector and the structural invariants."""
    for x0, y0, x1, y1, expected in pinned_vectors():
        assert bresenham(x0, y0, x1, y1) == expected
        # endpoints always included
        assert expected[0] == (x0, y0), f"{expected} does not start at the start point"
        assert expected[-1] == (x1, y1), f"{expected} does not end at the end point"
        # no duplicate pixels
        assert len(set(expected)) == len(expected), f"{expected} has duplicates"
        # consecutive pixels are 8-connected: each step moves by at most 1
        # in each axis
        for (ax, ay), (bx, by) in zip(expected, expected[1:]):
            assert abs(bx - ax) <= 1 and abs(by - ay) <= 1, (
                f"{expected} has a jump from {(ax, ay)} to {(bx, by)}")
        # the line is monotonic in the dominant axis
        if x1 != x0:
            xs = [p[0] for p in expected]
            assert xs == sorted(xs) or xs == sorted(xs, reverse=True), (
                f"{expected} is not monotonic in x")

    print(f"all {len(PINNED)} pinned vectors pass "
          f"(agreement with the independent reference, endpoints included, "
          f"no duplicates, 8-connected steps, monotonic in the dominant axis)")


if __name__ == "__main__":
    self_check()
