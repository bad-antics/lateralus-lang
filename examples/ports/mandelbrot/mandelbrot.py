"""
Mandelbrot escape-time checksum — idiomatic Python reference.

Computes, over a WIDTH x HEIGHT grid on x in [-2.5, 1.0], y in [-1.25, 1.25]
with MAX_ITER iterations, the sum of escape iteration counts and the number of
interior (non-escaping) points.  Prints both as exact integer checksums.
"""

WIDTH = 400
HEIGHT = 400
MAX_ITER = 1000
X_MIN, X_MAX = -2.5, 1.0
Y_MIN, Y_MAX = -1.25, 1.25


def mandelbrot_escape(width, height, max_iter, x_min, x_max, y_min, y_max):
    """Return (sum_of_iterations, interior_count)."""
    total = 0
    interior = 0
    for py in range(height):
        cy = y_min + (py / height) * (y_max - y_min)
        for px in range(width):
            cx = x_min + (px / width) * (x_max - x_min)
            zx = 0.0
            zy = 0.0
            i = 0
            while i < max_iter:
                zx2 = zx * zx
                zy2 = zy * zy
                if zx2 + zy2 > 4.0:
                    break
                new_zx = zx2 - zy2 + cx
                zy = 2.0 * zx * zy + cy
                zx = new_zx
                i += 1
            total += i
            if i == max_iter:
                interior += 1
    return total, interior


def main():
    total, interior = mandelbrot_escape(
        WIDTH, HEIGHT, MAX_ITER, X_MIN, X_MAX, Y_MIN, Y_MAX
    )
    print(f"total={total}")
    print(f"interior={interior}")


if __name__ == "__main__":
    main()
