"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys


# ── canonical benchmarks ──────────────────────────────────────────────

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


# ── xxHash64 (matches stdlib/xxhash.ltl) ──────────────────────────────

MASK64 = 0xFFFFFFFFFFFFFFFF
PRIME64_1 = 0x9E3779B185EBCA87
PRIME64_2 = 0xC2B2AE3D27D4EB4F
PRIME64_3 = 0x165667B19E3779F9
PRIME64_4 = 0x85EBCA77C2B2AE63
PRIME64_5 = 0x27D4EB2F165667C5


def _u64(x):
    return x & MASK64


def _rotl64(x, r):
    x &= MASK64
    r = r % 64
    if r == 0:
        return x
    return ((x << r) | (x >> (64 - r))) & MASK64


def _read_u64_le(buf, i):
    v = 0
    for j in range(8):
        v |= buf[i + j] << (j * 8)
    return v & MASK64


def _read_u32_le(buf, i):
    return buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)


def _round64(acc, inp):
    acc = _u64(acc + _u64(inp * PRIME64_2))
    acc = _rotl64(acc, 31)
    return _u64(acc * PRIME64_1)


def _merge_round(acc, val):
    val = _round64(0, val)
    acc = acc ^ val
    return _u64(_u64(acc * PRIME64_1) + PRIME64_4)


def xxhash64(data, seed):
    n = len(data)
    h = 0
    i = 0
    if n >= 32:
        v1 = _u64(seed + PRIME64_1 + PRIME64_2)
        v2 = _u64(seed + PRIME64_2)
        v3 = _u64(seed + 0)
        v4 = _u64(seed - PRIME64_1)
        while i + 32 <= n:
            v1 = _round64(v1, _read_u64_le(data, i))
            v2 = _round64(v2, _read_u64_le(data, i + 8))
            v3 = _round64(v3, _read_u64_le(data, i + 16))
            v4 = _round64(v4, _read_u64_le(data, i + 24))
            i += 32
        h = _u64(_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18))
        h = _merge_round(h, v1)
        h = _merge_round(h, v2)
        h = _merge_round(h, v3)
        h = _merge_round(h, v4)
    else:
        h = _u64(seed + PRIME64_5)
    h = _u64(h + n)
    while i + 8 <= n:
        k1 = _round64(0, _read_u64_le(data, i))
        h = _rotl64(h ^ k1, 27)
        h = _u64(_u64(h * PRIME64_1) + PRIME64_4)
        i += 8
    if i + 4 <= n:
        h = _u64(h ^ _u64(_read_u32_le(data, i) * PRIME64_1))
        h = _rotl64(h, 23)
        h = _u64(_u64(h * PRIME64_2) + PRIME64_3)
        i += 4
    while i < n:
        h = _u64(h ^ _u64(data[i] * PRIME64_5))
        h = _u64(_rotl64(h, 11) * PRIME64_1)
        i += 1
    h = h ^ (h >> 33)
    h = _u64(h * PRIME64_2)
    h = h ^ (h >> 29)
    h = _u64(h * PRIME64_3)
    h = h ^ (h >> 32)
    return h


def _lcg_next(state):
    return (state * 1103515245 + 12345) % 2147483648


def _generate_data(size, seed):
    data = [0] * size
    state = seed
    for i in range(size):
        state = _lcg_next(state)
        data[i] = state % 256
    return data


def bench_xxhash64():
    data = _generate_data(2000000, 42)
    return xxhash64(data, 0xC0FFEE)


# ── LZ4 compress/decompress (matches stdlib/lz4.ltl block format) ─────

LZ4_MINMATCH = 4


def _emit_var_len(out, v):
    while v >= 255:
        out.append(255)
        v -= 255
    out.append(v)


def lz4_compress(data):
    n = len(data)
    out = []
    if n < LZ4_MINMATCH + 15:
        out.append(0xF0 | n)
        _emit_var_len(out, n - LZ4_MINMATCH)
        out.extend(data)
        return out

    htab = [-1] * 65536

    anchor = 0
    i = 0
    end_limit = n - LZ4_MINMATCH

    while i <= end_limit:
        h = ((data[i] << 24) | (data[i + 1] << 16) | (data[i + 2] << 8) | data[i + 3]) & 0xFFFF
        ref = htab[h]
        htab[h] = i

        if ref >= 0 and data[ref:ref + LZ4_MINMATCH] == data[i:i + LZ4_MINMATCH]:
            match_len = LZ4_MINMATCH
            while (i + match_len < n and ref + match_len < n and
                   data[ref + match_len] == data[i + match_len]):
                match_len += 1

            lit_len = i - anchor
            fl = min(lit_len, 15) << 4
            ml = min(match_len, 15)
            out.append(fl | ml)
            _emit_var_len(out, lit_len - 15 if lit_len >= 15 else 0)
            out.extend(data[anchor:i])
            _emit_var_len(out, match_len - 15 if match_len >= 15 else 0)
            off = i - ref
            out.append(off & 0xFF)
            out.append((off >> 8) & 0xFF)

            i += match_len
            anchor = i
            for k in range(max(0, anchor - match_len), anchor - 1):
                hk = ((data[k] << 24) | (data[k + 1] << 16) | (data[k + 2] << 8) | data[k + 3]) & 0xFFFF
                htab[hk] = k
        else:
            i += 1

    lit_len = n - anchor
    fl = min(lit_len, 15) << 4
    out.append(fl)
    _emit_var_len(out, lit_len - 15 if lit_len >= 15 else 0)
    out.extend(data[anchor:n])
    out.append(0)
    return out


def lz4_decompress(data):
    out = []
    i = 0
    n = len(data)
    while i < n:
        tok = data[i]
        i += 1
        lit_len = tok >> 4
        if lit_len == 15:
            while i < n and data[i] == 255:
                lit_len += 255
                i += 1
            if i < n:
                lit_len += data[i]
                i += 1
        if lit_len > 0:
            out.extend(data[i:i + lit_len])
            i += lit_len
        if i >= n:
            break
        ml = tok & 0x0F
        if ml == 15:
            while i < n and data[i] == 255:
                ml += 255
                i += 1
            if i < n:
                ml += data[i]
                i += 1
        ml += LZ4_MINMATCH
        if i + 2 > n:
            break
        off = data[i] | (data[i + 1] << 8)
        i += 2
        start = len(out) - off
        for k in range(ml):
            out.append(out[start + k])
    return out


def _rand_data(size, seed):
    data = [0] * size
    state = seed
    for i in range(size):
        state = (state * 1103515245 + 12345) % 2147483648
        data[i] = state % 256
    return data


def bench_lz4():
    data = _rand_data(4000000, 42)
    comp = lz4_compress(data)
    dec = lz4_decompress(comp)
    ok = len(dec) == len(data) and dec == data
    return len(comp), ok


# ── ChaCha20 (RFC 8439) ───────────────────────────────────────────────

def _rotl32(v, c):
    return ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF


def _quarter_round(a, b, c, d):
    a = (a + b) & 0xFFFFFFFF
    d = _rotl32(d ^ a, 16)
    c = (c + d) & 0xFFFFFFFF
    b = _rotl32(b ^ c, 12)
    a = (a + b) & 0xFFFFFFFF
    d = _rotl32(d ^ a, 8)
    c = (c + d) & 0xFFFFFFFF
    b = _rotl32(b ^ c, 7)
    return a, b, c, d


def chacha20_block(key, counter, nonce):
    const = bytes(b"expand 32-byte k")
    state = [
        int.from_bytes(const[0:4], "little"),
        int.from_bytes(const[4:8], "little"),
        int.from_bytes(const[8:12], "little"),
        int.from_bytes(const[12:16], "little"),
        int.from_bytes(key[0:4], "little"),
        int.from_bytes(key[4:8], "little"),
        int.from_bytes(key[8:12], "little"),
        int.from_bytes(key[12:16], "little"),
        int.from_bytes(key[16:20], "little"),
        int.from_bytes(key[20:24], "little"),
        int.from_bytes(key[24:28], "little"),
        int.from_bytes(key[28:32], "little"),
        counter,
        int.from_bytes(nonce[0:4], "little"),
        int.from_bytes(nonce[4:8], "little"),
        int.from_bytes(nonce[8:12], "little"),
    ]
    work = list(state)
    for _ in range(10):
        work[0], work[1], work[2], work[3] = _quarter_round(work[0], work[1], work[2], work[3])
        work[5], work[6], work[7], work[4] = _quarter_round(work[5], work[6], work[7], work[4])
        work[10], work[11], work[8], work[9] = _quarter_round(work[10], work[11], work[8], work[9])
        work[15], work[12], work[13], work[14] = _quarter_round(work[15], work[12], work[13], work[14])
        work[0], work[5], work[10], work[15] = _quarter_round(work[0], work[5], work[10], work[15])
        work[1], work[6], work[11], work[12] = _quarter_round(work[1], work[6], work[11], work[12])
        work[2], work[7], work[8], work[13] = _quarter_round(work[2], work[7], work[8], work[13])
        work[3], work[9], work[14], work[4] = _quarter_round(work[3], work[9], work[14], work[4])
    out = bytearray()
    for i in range(16):
        out += ((state[i] + work[i]) & 0xFFFFFFFF).to_bytes(4, "little")
    return bytes(out)


def chacha20_xor(key, nonce, counter, data):
    keystream = bytearray()
    blocks_needed = (len(data) + 63) // 64
    for b in range(blocks_needed):
        ks = chacha20_block(key, counter + b, nonce)
        keystream += ks
    return bytes(a ^ b for a, b in zip(data, keystream[:len(data)]))


def bench_chacha20():
    data = _rand_data(1000000, 42)
    key = bytes(32)
    nonce = bytes(12)
    ct = chacha20_xor(key, nonce, 1, data)
    pt = chacha20_xor(key, nonce, 1, ct)
    ok = pt == bytes(data)
    return ok


# ── Aho-Corasick ──────────────────────────────────────────────────────

class AhoNode:
    __slots__ = ("next", "fail", "out")

    def __init__(self):
        self.next = {}
        self.fail = 0
        self.out = False


def aho_corasick_build(patterns):
    nodes = [AhoNode()]
    for pat in patterns:
        node = 0
        for ch in pat:
            if ch not in nodes[node].next:
                nodes[node].next[ch] = len(nodes)
                nodes.append(AhoNode())
            node = nodes[node].next[ch]
        nodes[node].out = True
    from collections import deque
    q = deque()
    for ch, nxt in nodes[0].next.items():
        q.append(nxt)
    while q:
        r = q.popleft()
        for ch, u in nodes[r].next.items():
            q.append(u)
            f = nodes[r].fail
            while f and ch not in nodes[f].next:
                f = nodes[f].fail
            nodes[u].fail = nodes[f].next.get(ch, 0) if f else 0
            nodes[u].out = nodes[u].out or nodes[nodes[u].fail].out
    return nodes


def aho_corasick_find_all(nodes, text):
    hits = 0
    state = 0
    for ch in text:
        while state and ch not in nodes[state].next:
            state = nodes[state].fail
        state = nodes[state].next.get(ch, 0)
        if nodes[state].out:
            hits += 1
    return hits


def _rand_text(size, seed):
    state = seed
    chars = []
    for _ in range(size):
        state = (state * 1103515245 + 12345) % 2147483648
        chars.append(chr(ord("a") + state % 26))
    return "".join(chars)


def _rand_patterns(count, length, seed):
    state = seed
    pats = []
    for _ in range(count):
        pat = []
        for _ in range(length):
            state = (state * 1103515245 + 2147483648) % 2147483648
            pat.append(chr(ord("a") + state % 26))
        pats.append("".join(pat))
    return pats


def bench_aho_corasick():
    text = _rand_text(1000000, 42)
    patterns = _rand_patterns(1000, 8, 12345)
    nodes = aho_corasick_build(patterns)
    return aho_corasick_find_all(nodes, text)


# ── Radix sort u32 (LSD, base-256) ────────────────────────────────────

def radix_sort_u32(arr):
    result = list(arr)
    n = len(result)
    if n <= 1:
        return result
    for pass_ in range(4):
        counts = [0] * 256
        for v in result:
            byte = (v >> (pass_ * 8)) & 0xFF
            counts[byte] += 1
        total = 0
        for b in range(256):
            c = counts[b]
            counts[b] = total
            total += c
        output = [0] * n
        for v in result:
            byte = (v >> (pass_ * 8)) & 0xFF
            pos = counts[byte]
            output[pos] = v
            counts[byte] = pos + 1
        result = output
    return result


def _rand_keys(count, seed):
    state = seed
    keys = [0] * count
    for i in range(count):
        state = (state * 1103515245 + 12345) % 2147483648
        keys[i] = state
    return keys


def bench_radix_sort_u32():
    keys = _rand_keys(100000, 42)
    sorted_keys = radix_sort_u32(keys)
    ok = all(sorted_keys[i] <= sorted_keys[i + 1] for i in range(len(sorted_keys) - 1))
    return ok, sorted_keys[0], sorted_keys[-1]


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "bench_xxhash64": bench_xxhash64,
    "bench_lz4": bench_lz4,
    "bench_chacha20": bench_chacha20,
    "bench_aho_corasick": bench_aho_corasick,
    "bench_radix_sort_u32": bench_radix_sort_u32,
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
