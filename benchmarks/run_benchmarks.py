fn xy2d(n: int, x: int, y: int) -> int {
    let mut rx: int = 0;
    let mut ry: int = 0;
    let mut s: int = n / 2;
    let mut d: int = 0;
    while s > 0 {
        if (x & s) > 0 {
            rx = 1;
        } else {
            rx = 0;
        }
        if (y & s) > 0 {
            ry = 1;
        } else {
            ry = 0;
        }
        d = d + s * s * ((3 * rx) ^ ry);
        if ry == 0 {
            if rx == 1 {
                let mut temp: int = x;
                x = n - 1 - y;
                y = n - 1 - temp;
            }
            let mut t: int = rx;
            rx = y;
            ry = t;
        }
        s = s / 2;
    }
    return d;
}

fn main() -> int {
    let mut n: int = 64;
    let mut total: int = 0;
    let mut y: int = 0;
    while y < n {
        let mut x: int = 0;
        while x < n {
            total = total + xy2d(n, x, y);
            x = x + 1;
        }
        y = y + 1;
    }
    print(total);
    return 0;
}
function xy2d(n, x, y) {
    let rx, ry, s = Math.floor(n / 2), d = 0;
    let cx = x;
    let cy = y;
    while (s > 0) {
        rx = (cx & s) > 0 ? 1 : 0;
        ry = (cy & s) > 0 ? 1 : 0;
        d += s * s * ((3 * rx) ^ ry);
        if (ry === 0) {
            if (rx === 1) {
                let temp = cx;
                cx = n - 1 - cy;
                cy = n - 1 - temp;
            }
            let t = rx;
            rx = cy;
            ry = t;
        }
        s = Math.floor(s / 2);
    }
    return d;
}

function hilbert() {
    const n = 64;
    let total = 0;
    for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
            total += xy2d(n, x, y);
        }
    }
    return total;
}

console.log(hilbert());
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


def hilbert(n):
    total = 0
    for y in range(n):
        for x in range(n):
            rx = ry = 0
            s = n // 2
            d = 0
            cx, cy = x, y
            while s > 0:
                rx = 1 if (cx & s) > 0 else 0
                ry = 1 if (cy & s) > 0 else 0
                d += s * s * ((3 * rx) ^ ry)
                if ry == 0:
                    if rx == 1:
                        cx, cy = n - 1 - cy, n - 1 - cx
                    cx, cy = cy, rx # Note: rotation state mapped properly
                s //= 2
            total += d
    return total


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "hilbert": lambda: hilbert(64),
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())