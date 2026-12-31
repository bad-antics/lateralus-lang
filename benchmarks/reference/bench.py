"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys
from pathlib import Path

# Make the lateralus-friendly module shims (benchmarks/*.py) importable.
_BENCH_ROOT = str(Path(__file__).resolve().parent.parent)
if _BENCH_ROOT not in sys.path:
    sys.path.insert(0, _BENCH_ROOT)

import aho_corasick as _aho
import chacha20 as _chacha20
import lz4 as _lz4
import radix_sort as _radix
import xxhash as _xxhash


# -- stdlib micro-benchmark data helpers (identical to src/stdlib.ltl) -------

def _seed_block():
    return bytes((i * 31) % 256 for i in range(256))


def _grow(base: bytes, n: int) -> bytes:
    out = base
    while len(out) < n:
        out += out
    return out[:n]


def xxhash64():
    data = _grow(_seed_block(), 2 << 20)
    return f"xxhash64 {_xxhash.xxh64(data, 0)}"


def lz4():
    data = _grow(_seed_block(), 4 << 20)
    c = _lz4.compress(data)
    d = bytes(_lz4.decompress(c))
    return f"lz4 ok={str(d == data).lower()} clen={len(c)} digest={_xxhash.xxh64(d, 0)}"


def chacha20():
    data = _grow(_seed_block(), 1 << 20)
    key, nonce = _seed_block()[:32], _seed_block()[:12]
    ct = _chacha20.encrypt(key, nonce, 0, data)
    return (f"chacha20 len={len(ct)} head={bytes(ct[:16]).hex()} "
            f"digest={_xxhash.xxh64(ct, 0)}")


def aho_corasick():
    pats = ["pa" + str(1000 + i) for i in range(1000)]
    tb = "".join(pats[:30]).encode() + bytes(120 + f % 7 for f in range(76))
    text = _grow(tb, 1 << 20)
    return f"aho_corasick hits={_aho.count_matches(pats, text)}"


def radix_sort_u32():
    keys = [(i * 2654435761 + 12345) % (1 << 32) for i in range(100000)]
    s = _radix.radix_sort_u32(keys)
    ok = all(s[k] >= s[k - 1] for k in range(1, len(s)))
    return (f"radix_sort_u32 ok={str(ok).lower()} "
            f"head={s[0]},{s[1]},{s[2]},{s[3]} "
            f"tail={s[-4]},{s[-3]},{s[-2]},{s[-1]}")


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


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "xxhash64": xxhash64,
    "lz4": lz4,
    "chacha20": chacha20,
    "aho_corasick": aho_corasick,
    "radix_sort_u32": radix_sort_u32,
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
