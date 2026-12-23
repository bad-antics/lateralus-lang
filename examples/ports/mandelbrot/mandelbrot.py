"""Mandelbrot escape-time checksum.

Computes, over a WIDTH x HEIGHT grid on x in [-2.5, 1.0] and
y in [-1.25, 1.25], the sum of escape iteration counts (capped at
MAX_ITER) and the number of interior points that never escape.
The two integers form an exact checksum: any correct implementation
performing the same IEEE-754 double arithmetic in the same order
must print identical values.
"""

WIDTH = 400
HEIGHT = 400
MAX_ITER = 1000


def escape_count(cx, cy):
    zr = 0.0
    zi = 0.0
    count = 0
    while count < MAX_ITER:
        zr2 = zr * zr
        zi2 = zi * zi
        if zr2 + zi2 > 4.0:
            break
        zi = 2.0 * zr * zi + cy
        zr = zr2 - zi2 + cx
        count += 1
    return count


def main():
    total = 0
    interior = 0
    for py in range(HEIGHT):
        cy = -1.25 + 2.5 * py / (HEIGHT - 1)
        for px in range(WIDTH):
            cx = -2.5 + 3.5 * px / (WIDTH - 1)
            count = escape_count(cx, cy)
            total += count
            if count == MAX_ITER:
                interior += 1
    print(total)
    print(interior)


if __name__ == "__main__":
    main()
