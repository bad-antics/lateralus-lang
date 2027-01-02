"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys


def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def sieve(n):
    is_prime = [True] * (n + 1)
    is_prime[0] = False
    is_prime[1] = False
    p = 2
    while p * p <= n:
        if is_prime[p]:
            j = p * p
            while j <= n:
                is_prime[j] = False
                j += p
        p += 1
    return sum(1 for x in is_prime if x)


def mandelbrot(width, height, max_iter):
    total = 0
    for y in range(height):
        for x in range(width):
            cx = -2.0 + (x / width) * 3.0
            cy = -1.5 + (y / height) * 3.0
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
    return total


def nbody(n_bodies, iterations):
    xs = [0.0, 4.84, 8.34, 12.89, 15.37]
    ys = [0.0, 1.16, 4.12, 11.73, 25.92]
    vxs = [0.0, 0.00166, 0.00277, 0.00296, 0.00268]
    vys = [0.0, 0.00769, 0.00499, 0.00237, 0.00150]
    ms = [39.47, 0.0377, 0.113, 0.0349, 0.0534]
    for _ in range(iterations):
        for i in range(n_bodies):
            for j in range(i + 1, n_bodies):
                dx = xs[i] - xs[j]
                dy = ys[i] - ys[j]
                d2 = dx * dx + dy * dy + 0.0001
                d = math.sqrt(d2)
                mag = 0.01 / (d2 * d)
                vxs[i] -= dx * ms[j] * mag
                vys[i] -= dy * ms[j] * mag
                vxs[j] += dx * ms[i] * mag
                vys[j] += dy * ms[i] * mag
        for k in range(n_bodies):
            xs[k] += 0.01 * vxs[k]
            ys[k] += 0.01 * vys[k]
    return sum(xs) + sum(ys)


class Tree:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right


def make_tree(depth):
    if depth == 0:
        return 0
    return Tree(make_tree(depth - 1), make_tree(depth - 1))


def check_tree(node):
    if node == 0:
        return 1
    return 1 + check_tree(node.left) + check_tree(node.right)


def fresh_filament(moves):
    """
    Count fresh filament advanced across split retractions in 3D printing.

    A slicer can retract filament during travel and restore it over several
    moves.  This tracks the length still retracted and counts only forward
    motion beyond it.

    Returns: (fresh_units, final_retracted)
    - fresh_units: total fresh filament advanced
    - final_retracted: amount still retracted at the end

    Example: [100, -30, 10, 25, -20] -> (105, 20)
    """
    retracted = 0
    fresh = 0
    for move in moves:
        if move < 0:
            retracted += -move
        else:
            if retracted > 0:
                un_retract = min(move, retracted)
                retracted -= un_retract
                fresh += move - un_retract
            else:
                fresh += move
    return fresh, retracted


def fresh_filament_max_pos(moves):
    """
    Independent check: fresh filament equals maximum cumulative position.

    This provides an alternative way to verify the fresh_filament calculation.
    """
    pos = 0
    max_pos = 0
    for move in moves:
        pos += move
        if pos > max_pos:
            max_pos = pos
    return max_pos


def bench_fresh_filament():
    """
    Deterministic workload for benchmarking fresh filament calculation.
    Simulates a complex print with many retractions and restorations.
    """
    # Generate a realistic print sequence with retractions
    moves = []
    for i in range(10000):
        if i % 100 == 0:
            # Retraction
            moves.append(-50)
        elif i % 100 == 50:
            # Restoration spread over several moves
            moves.append(10)
            moves.append(10)
            moves.append(10)
            moves.append(10)
            moves.append(10)
        else:
            # Normal extrusion
            moves.append(5)

    fresh, retracted = fresh_filament(moves)
    # Verify against independent check
    max_pos = fresh_filament_max_pos(moves)
    assert fresh == max_pos, f"Mismatch: {fresh} != {max_pos}"
    return fresh


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "fresh_filament": bench_fresh_filament,
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
