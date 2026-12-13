"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys

# ── stdlib suite: deterministic xorshift32 input generator ─────────────
# Bit-exact with the generator used in benchmarks/src/stdlib_*.ltl and
# benchmarks/reference/bench.js.
_M32 = 0xFFFFFFFF
_M64 = 0xFFFFFFFFFFFFFFFF


def xorshift32(x):
    x ^= (x << 13) & _M32
    x &= _M32
    x ^= x >> 17
    x ^= (x << 5) & _M32
    return x & _M32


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


# ── stdlib suite reference implementations ─────────────────────────────
# Each one mirrors the vendored stdlib algorithm in
# benchmarks/src/stdlib_*.ltl bit-for-bit, using only the standard
# library (pure Python xxhash / lz4 / chacha20 implementations).

# --- XXH64 (canonical, matches stdlib/xxhash.ltl) ----------------------
_XXH_P1 = 0x9E3779B185EBCA87
_XXH_P2 = 0xC2B2AE3D27D4EB4F
_XXH_P3 = 0x165667B19E3779F9
_XXH_P4 = 0x85EBCA77C2B2AE63
_XXH_P5 = 0x27D4EB2F165667C5


def _xxh_rd64(b, i):
    return b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24) \
        | (b[i + 4] << 32) | (b[i + 5] << 40) | (b[i + 6] << 48) | (b[i + 7] << 56)


def _xxh_rd32(b, i):
    return b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24)


def _xxh_rotl(v, r):
    return ((v << r) | (v >> (64 - r))) & _M64


def _xxh_round(acc, inp):
    acc = (acc + (inp * _XXH_P2 & _M64)) & _M64
    acc = _xxh_rotl(acc, 31)
    return acc * _XXH_P1 & _M64


def _xxh_merge(acc, val):
    val = _xxh_round(0, val)
    acc ^= val
    return (acc * _XXH_P1 + _XXH_P4) & _M64


def xxhash64_stdlib():
    n = 2097152
    data = bytearray(n)
    s = 0x1A2B3C4D
    for i in range(n):
        s = xorshift32(s)
        data[i] = s & 0xFF
    buf = data
    i = 0
    if n >= 32:
        v1 = (_XXH_P1 + _XXH_P2) & _M64
        v2 = _XXH_P2
        v3 = 0
        v4 = (0 - _XXH_P1) & _M64
        while i + 32 <= n:
            v1 = _xxh_round(v1, _xxh_rd64(buf, i))
            v2 = _xxh_round(v2, _xxh_rd64(buf, i + 8))
            v3 = _xxh_round(v3, _xxh_rd64(buf, i + 16))
            v4 = _xxh_round(v4, _xxh_rd64(buf, i + 24))
            i += 32
        h = (_xxh_rotl(v1, 1) + _xxh_rotl(v2, 7) + _xxh_rotl(v3, 12)
             + _xxh_rotl(v4, 18)) & _M64
        h = _xxh_merge(h, v1)
        h = _xxh_merge(h, v2)
        h = _xxh_merge(h, v3)
        h = _xxh_merge(h, v4)
    else:
        h = _XXH_P5
    h = (h + n) & _M64
    while i + 8 <= n:
        h = _xxh_rotl(h ^ _xxh_round(0, _xxh_rd64(buf, i)), 27)
        h = (h * _XXH_P1 + _XXH_P4) & _M64
        i += 8
    if i + 4 <= n:
        h ^= _xxh_rd32(buf, i) * _XXH_P1 & _M64
        h = _xxh_rotl(h, 23)
        h = (h * _XXH_P2 + _XXH_P3) & _M64
        i += 4
    while i < n:
        h ^= buf[i] * _XXH_P5 & _M64
        h = _xxh_rotl(h, 11) * _XXH_P1 & _M64
        i += 1
    h ^= h >> 33
    h = h * _XXH_P2 & _M64
    h ^= h >> 29
    h = h * _XXH_P3 & _M64
    h ^= h >> 32
    return h


# --- LZ4 block compress + decompress round-trip ------------------------
_LZ4_MINMATCH = 4
_LZ4_MAXD = 65535
_LZ4_MF_LIMIT = 12
_LZ4_LAST_LITS = 5


def _lz4_hash(b0, b1, b2, b3):
    v = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)
    return (v * 2654435761) >> 20 & 4095


def lz4_stdlib():
    n = 4194304
    data = bytearray(n)
    for i in range(n):
        if (i & 255) == 255:
            data[i] = (i >> 8) & 0xFF
        else:
            j = i & 4095
            data[i] = ((j + 1) * 2654435761) >> 13 & 0xFF

    out = bytearray(n + 16512)
    op = 0
    htab = [-1] * 4096
    anchor = 0
    i = 0
    end_limit = n - _LZ4_MF_LIMIT - _LZ4_LAST_LITS
    while i <= end_limit:
        hv = _lz4_hash(data[i], data[i + 1], data[i + 2], data[i + 3])
        ref_pos = htab[hv]
        htab[hv] = i
        if (ref_pos >= 0 and i - ref_pos <= _LZ4_MAXD
                and data[ref_pos] == data[i]
                and data[ref_pos + 1] == data[i + 1]
                and data[ref_pos + 2] == data[i + 2]
                and data[ref_pos + 3] == data[i + 3]):
            mlen = 4
            while i + mlen < n - _LZ4_LAST_LITS \
                    and data[ref_pos + mlen] == data[i + mlen]:
                mlen += 1
            lit_len = i - anchor
            mlen_t = mlen - _LZ4_MINMATCH
            out[op] = ((min(lit_len, 15) << 4) | min(mlen_t, 15)) & 0xFF
            op += 1
            if lit_len >= 15:
                v = lit_len - 15
                while v >= 255:
                    out[op] = 255
                    op += 1
                    v -= 255
                out[op] = v
                op += 1
            out[op:op + lit_len] = data[anchor:anchor + lit_len]
            op += lit_len
            off = i - ref_pos
            out[op] = off & 0xFF
            out[op + 1] = (off >> 8) & 0xFF
            op += 2
            if mlen_t >= 15:
                v = mlen_t - 15
                while v >= 255:
                    out[op] = 255
                    op += 1
                    v -= 255
                out[op] = v
                op += 1
            i += mlen
            anchor = i
        else:
            i += 1
    lit_len = n - anchor
    if lit_len >= 15:
        out[op] = 0xF0
        op += 1
        v = lit_len - 15
        while v >= 255:
            out[op] = 255
            op += 1
            v -= 255
        out[op] = v
        op += 1
    else:
        out[op] = (lit_len << 4) & 0xFF
        op += 1
    out[op:op + lit_len] = data[anchor:]
    op += lit_len
    comp_len = op

    rec = bytearray(n)
    rp = 0
    ip = 0
    while ip < comp_len:
        tok = out[ip]
        ip += 1
        lit = (tok >> 4) & 0x0F
        if lit == 15:
            while True:
                b = out[ip]
                ip += 1
                lit += b
                if b != 255:
                    break
        rec[rp:rp + lit] = out[ip:ip + lit]
        rp += lit
        ip += lit
        if ip >= comp_len:
            break
        off = out[ip] | (out[ip + 1] << 8)
        ip += 2
        ml = tok & 0x0F
        if ml == 15:
            while True:
                b = out[ip]
                ip += 1
                ml += b
                if b != 255:
                    break
        ml += _LZ4_MINMATCH
        start = rp - off
        for m in range(ml):
            rec[rp] = rec[start + m]
            rp += 1
    ok = rp == n and rec == data
    return comp_len if ok else -1


# --- ChaCha20 (RFC 8439, matches stdlib/chacha20.ltl) ------------------
_CC_M32 = 0xFFFFFFFF
_CC_KEY = [0x00010203, 0x04050607, 0x08090A0B, 0x0C0D0E0F,
           0x10111213, 0x14151617, 0x18191A1B, 0x1C1D1E1F]
_CC_NONCE = [0x11223344, 0x55667788, 0x09ABCDEF]
_CC_QR = [(0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15),
          (0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13), (3, 4, 9, 14)]


def _cc_rotl(v, r):
    return ((v << r) | (v >> (32 - r))) & _CC_M32


def _cc_block(state):
    w = list(state)
    for _ in range(10):
        for a, b, c, d in _CC_QR:
            w[a] = (w[a] + w[b]) & _CC_M32
            w[d] = _cc_rotl(w[d] ^ w[a], 16)
            w[c] = (w[c] + w[d]) & _CC_M32
            w[b] = _cc_rotl(w[b] ^ w[c], 12)
            w[a] = (w[a] + w[b]) & _CC_M32
            w[d] = _cc_rotl(w[d] ^ w[a], 8)
            w[c] = (w[c] + w[d]) & _CC_M32
            w[b] = _cc_rotl(w[b] ^ w[c], 7)
    return [(w[i] + state[i]) & _CC_M32 for i in range(16)]


def chacha20_stdlib():
    n = 1048576
    total = 0
    counter = 1
    s = 0x0BADF00D
    for _ in range(n // 64):
        state = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574] \
            + _CC_KEY + [counter & _CC_M32] + _CC_NONCE
        ks = _cc_block(state)
        for w in ks:
            for shift in (0, 8, 16, 24):
                s = xorshift32(s)
                total += (s & 0xFF) ^ ((w >> shift) & 0xFF)
        counter += 1
    return total


# --- Aho-Corasick (matches stdlib/aho_corasick.ltl) --------------------
_AC_NP = 1000
_AC_PLEN = 8
_AC_TEXTN = 1048576


def _ac_pattern_byte(k, j):
    s = (0xF00DFACE ^ ((k * 2654435761) & _M32)) & _M32
    for _ in range(j + 1):
        s = xorshift32(s)
    return 97 + (s % 26)


def aho_corasick_stdlib():
    np, plen, tn = _AC_NP, _AC_PLEN, _AC_TEXTN
    patterns = [[_ac_pattern_byte(k, j) for j in range(plen)]
                for k in range(np)]
    text = [0] * tn
    s = 0x5EED5EED
    for i in range(tn):
        s = xorshift32(s)
        text[i] = 97 + (s % 26)
    for k in range(np):
        for j in range(plen):
            text[k * 1000 + j] = patterns[k][j]

    # goto/fail/output automaton, same semantics as stdlib/aho_corasick.ltl
    goto = [{}]
    fail = [0]
    output = [[]]
    for pi, p in enumerate(patterns):
        node = 0
        for c in p:
            nxt = goto[node].get(c)
            if nxt is None:
                goto.append({})
                fail.append(0)
                output.append([])
                nxt = len(goto) - 1
                goto[node][c] = nxt
            node = nxt
        output[node].append(pi)
    queue = [child for child in goto[0].values()]
    for child in queue:
        fail[child] = 0
    while queue:
        nxt_queue = []
        for u in queue:
            for c, v in goto[u].items():
                nxt_queue.append(v)
                f = fail[u]
                while f > 0 and c not in goto[f]:
                    f = fail[f]
                fb = 0
                g = goto[f].get(c)
                if g is not None and g != v:
                    fb = g
                fail[v] = fb
                output[v] = output[v] + output[fb]
        queue = nxt_queue

    hits = 0
    node = 0
    for c in text:
        while node > 0 and c not in goto[node]:
            node = fail[node]
        nxt = goto[node].get(c)
        if nxt is not None:
            node = nxt
        hits += len(output[node])
    return hits


# --- radix_sort_u32 over 100,000 keys ----------------------------------
def radix_sort_stdlib():
    n = 100000
    keys = [0] * n
    s = 0xABCDEF01
    for i in range(n):
        s = xorshift32(s)
        keys[i] = s & _M32
    ordered = sorted(keys)
    total = 0
    for i, v in enumerate(ordered):
        total = (total + (i + 1) * v) & _M64
    return total


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "stdlib_xxhash": xxhash64_stdlib,
    "stdlib_lz4": lz4_stdlib,
    "stdlib_chacha20": chacha20_stdlib,
    "stdlib_aho_corasick": aho_corasick_stdlib,
    "stdlib_radix_sort": radix_sort_stdlib,
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
