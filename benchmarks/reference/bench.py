"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys

import lz4.frame
from Crypto.Cipher import ChaCha20


def fnv1a_64(data: bytes) -> str:
    """FNV-1a 64-bit hash. Returns hex digest."""
    h = 0xCBF29CE484222325
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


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


def fnv1a_64_bench(data: bytes) -> str:
    """FNV-1a 64-bit hash over data. Returns hex digest."""
    return fnv1a_64(data)


def lz4_roundtrip_bench(data: bytes) -> int:
    """lz4 compress + decompress round-trip. Returns decompressed length."""
    compressed = lz4.frame.compress(data)
    decompressed = lz4.frame.decompress(compressed)
    return len(decompressed)


def chacha20_encrypt_bench(data: bytes, key: bytes, nonce: bytes) -> str:
    """ChaCha20 encrypt data. Returns hex of first 16 bytes of ciphertext."""
    cipher = ChaCha20.new(key=key, nonce=nonce)
    ct = cipher.encrypt(data)
    return ct[:16].hex()


class AhoCorasickNode:
    __slots__ = ("goto", "fail", "output")

    def __init__(self):
        self.goto = {}
        self.fail = 0
        self.output = []


def build_aho_corasick(patterns: list[str]) -> list[AhoCorasickNode]:
    nodes = [AhoCorasickNode()]
    # Build trie
    for pid, pat in enumerate(patterns):
        node = 0
        for ch in pat:
            if ch not in nodes[node].goto:
                nodes[node].goto[ch] = len(nodes)
                nodes.append(AhoCorasickNode())
            node = nodes[node].goto[ch]
        nodes[node].output.append(pid)
    # Build failure links (BFS)
    from collections import deque
    q = deque()
    for ch, nxt in nodes[0].goto.items():
        q.append(nxt)
    while q:
        r = q.popleft()
        for ch, s in nodes[r].goto.items():
            q.append(s)
            state = nodes[r].fail
            while state and ch not in nodes[state].goto:
                state = nodes[state].fail
            nodes[s].fail = nodes[state].goto.get(ch, 0)
            nodes[s].output.extend(nodes[nodes[s].fail].output)
    return nodes


def aho_corasick_search(text: str, patterns: list[str]) -> int:
    """Count pattern matches in text using Aho-Corasick. Returns total match count."""
    nodes = build_aho_corasick(patterns)
    count = 0
    state = 0
    for ch in text:
        while state and ch not in nodes[state].goto:
            state = nodes[state].fail
        state = nodes[state].goto.get(ch, 0)
        count += len(nodes[state].output)
    return count


def radix_sort_u32(keys: list[int]) -> list[int]:
    """LSD radix sort on unsigned 32-bit integers. Returns sorted list."""
    if not keys:
        return []
    arr = list(keys)
    # 8-bit digits, 4 passes
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for val in arr:
            digit = (val >> shift) & 0xFF
            buckets[digit].append(val)
        arr = [v for b in buckets for v in b]
    return arr


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "fnv1a_64": lambda: fnv1a_64_bench(b"\x00" * (2 * 1024 * 1024)),
    "lz4_roundtrip": lambda: lz4_roundtrip_bench(b"\x00" * (4 * 1024 * 1024)),
    "chacha20_encrypt": lambda: chacha20_encrypt_bench(
        b"\x00" * (1 * 1024 * 1024),
        b"\x00" * 32,
        b"\x00" * 12,
    ),
    "aho_corasick": lambda: aho_corasick_search(
        "a" * (1 * 1024 * 1024),
        ["aa"] * 1000,
    ),
    "radix_sort_u32": lambda: (
        lambda s: s[0] + s[-1]
    )(radix_sort_u32([(i * 2654435761) & 0xFFFFFFFF for i in range(100000)])),
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
