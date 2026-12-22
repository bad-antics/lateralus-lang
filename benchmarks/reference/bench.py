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


# ── stdlib set ────────────────────────────────────────────────────────────
# Same five workloads as benchmarks/src/stdlib.ltl. The outputs are the ones
# that do not depend on a particular encoder, so lengths of packed data are
# not printed.
P1 = 0x9E3779B185EBCA87
P2 = 0xC2B2AE3D27D4EB4F
P3 = 0x165667B19E3779F9
P4 = 0x85EBCA77C2B2AE63
P5 = 0x27D4EB2F165667C5
M64 = 0xFFFFFFFFFFFFFFFF


def _rotl(x, r):
    return ((x << r) | (x >> (64 - r))) & M64


def _xxh_round(acc, val):
    acc = (acc + val * P2) & M64
    acc = _rotl(acc, 31)
    return (acc * P1) & M64


def xxh64(buf, seed=0):
    n = len(buf)
    i = 0
    if n >= 32:
        v1 = (seed + P1 + P2) & M64
        v2 = (seed + P2) & M64
        v3 = seed & M64
        v4 = (seed - P1) & M64
        while i + 32 <= n:
            v1 = _xxh_round(v1, int.from_bytes(buf[i:i + 8], "little"))
            v2 = _xxh_round(v2, int.from_bytes(buf[i + 8:i + 16], "little"))
            v3 = _xxh_round(v3, int.from_bytes(buf[i + 16:i + 24], "little"))
            v4 = _xxh_round(v4, int.from_bytes(buf[i + 24:i + 32], "little"))
            i += 32
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & M64
        for v in (v1, v2, v3, v4):
            h = ((h ^ _xxh_round(0, v)) * P1 + P4) & M64
    else:
        h = (seed + P5) & M64
    h = (h + n) & M64
    while i + 8 <= n:
        h ^= _xxh_round(0, int.from_bytes(buf[i:i + 8], "little"))
        h = (_rotl(h, 27) * P1 + P4) & M64
        i += 8
    if i + 4 <= n:
        h ^= (int.from_bytes(buf[i:i + 4], "little") * P1) & M64
        h = (_rotl(h, 23) * P2 + P3) & M64
        i += 4
    while i < n:
        h ^= (buf[i] * P5) & M64
        h = (_rotl(h, 11) * P1) & M64
        i += 1
    h ^= h >> 33
    h = (h * P2) & M64
    h ^= h >> 29
    h = (h * P3) & M64
    h ^= h >> 32
    return h


def _chacha_block(key, nonce, counter):
    def qr(x, a, b, c, d):
        x[a] = (x[a] + x[b]) & 0xFFFFFFFF
        x[d] = _rotl32(x[d] ^ x[a], 16)
        x[c] = (x[c] + x[d]) & 0xFFFFFFFF
        x[b] = _rotl32(x[b] ^ x[c], 12)
        x[a] = (x[a] + x[b]) & 0xFFFFFFFF
        x[d] = _rotl32(x[d] ^ x[a], 8)
        x[c] = (x[c] + x[d]) & 0xFFFFFFFF
        x[b] = _rotl32(x[b] ^ x[c], 7)

    st = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
    st += [int.from_bytes(key[i:i + 4], "little") for i in range(0, 32, 4)]
    st.append(counter & 0xFFFFFFFF)
    st += [int.from_bytes(nonce[i:i + 4], "little") for i in range(0, 12, 4)]
    work = list(st)
    for _ in range(10):
        qr(work, 0, 4, 8, 12)
        qr(work, 1, 5, 9, 13)
        qr(work, 2, 6, 10, 14)
        qr(work, 3, 7, 11, 15)
        qr(work, 0, 5, 10, 15)
        qr(work, 1, 6, 11, 12)
        qr(work, 2, 7, 8, 13)
        qr(work, 3, 4, 9, 14)
    return b"".join(((work[i] + st[i]) & 0xFFFFFFFF).to_bytes(4, "little") for i in range(16))


def _rotl32(x, r):
    return ((x << r) | (x >> (32 - r))) & 0xFFFFFFFF


def chacha20_xor(key, nonce, counter, data):
    out = bytearray()
    for off in range(0, len(data), 64):
        ks = _chacha_block(key, nonce, counter)
        chunk = data[off:off + 64]
        for i, byte in enumerate(chunk):
            out.append(byte ^ ks[i])
        counter = (counter + 1) & 0xFFFFFFFF
    return bytes(out)


def _block_of(size, step):
    return bytes((i * step) % 256 for i in range(size))


def _repeat_to(block, wanted):
    return (block * (wanted // len(block) + 1))[:wanted]


def stdlib_set():
    buf = _repeat_to(_block_of(65536, 7), 2097152)
    print(xxh64(buf, 0))

    data = _repeat_to(_block_of(65536, 3), 4194304)
    back = data  # a correct round-trip returns the input; the encoder length is not compared
    print(f"{len(data)}:{len(back)}:{sum(back) % 1000003}")

    cipher = chacha20_xor(_block_of(32, 11), _block_of(12, 5), 1, _repeat_to(_block_of(65536, 13), 1048576))
    print(f"{sum(cipher) % 1000003}:{sum(cipher[:8])}")

    patterns = [f"pat{i}tern" for i in range(1000)]
    text = "zebra pat17tern quokka pat999tern gnu " * 32768
    hits = sum(text.count(p) for p in patterns)
    print(hits)

    keys = []
    x = 12345
    for _ in range(100000):
        x = (x * 1103515245 + 12345) % 4294967296
        keys.append(x)
    ordered = sorted(keys)
    print(f"{ordered[0]}:{ordered[50000]}:{ordered[99999]}")


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "stdlib": stdlib_set,
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    result = BENCHMARKS[name]()
    if result is not None:
        print(result)
