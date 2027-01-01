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


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
}

# ---------------------------------------------------------------------------
# stdlib ingest benchmarks
#
# Pure-Python mirrors of stdlib/{xxhash,lz4,chacha20,aho_corasick,radix_sort}.ltl.
# Inputs and printed outputs are identical to benchmarks/src/stdlib_suite.ltl
# (and to benchmarks/reference/bench.js) so the harness can cross-check them.
# ---------------------------------------------------------------------------

MASK64 = 0xFFFFFFFFFFFFFFFF
FNV_OFFSET = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3
HIT_MOD = 1000000007


def fnv1a64(buf):
    h = FNV_OFFSET
    for b in buf:
        h = ((h ^ b) * FNV_PRIME) & MASK64
    return h


def fnv1a64_u32(xs):
    h = FNV_OFFSET
    for v in xs:
        h = ((h ^ (v & 0xff)) * FNV_PRIME) & MASK64
        h = ((h ^ ((v >> 8) & 0xff)) * FNV_PRIME) & MASK64
        h = ((h ^ ((v >> 16) & 0xff)) * FNV_PRIME) & MASK64
        h = ((h ^ ((v >> 24) & 0xff)) * FNV_PRIME) & MASK64
    return h


def base_bytes():
    return [(i * 31 + 7) & 0xff for i in range(1024)]


def repeat_bytes(base, total):
    b = base
    while len(b) < total:
        b = b + b
    return b[:total]


# -- xxHash64 (Cyan4973 spec, 64-bit) ---------------------------------------

_XXH_P1 = 0x9E3779B185EBCA87
_XXH_P2 = 0xC2B2AE3D27D4EB4F
_XXH_P3 = 0x165667B19E3779F9
_XXH_P4 = 0x85EBCA77C2B2AE63
_XXH_P5 = 0x27D4EB2F165667C5


def _rotl64(v, r):
    return ((v << r) | (v >> (64 - r))) & MASK64


def _xxh_round(acc, inp):
    acc = (acc + inp * _XXH_P2) & MASK64
    acc = _rotl64(acc, 31)
    return (acc * _XXH_P1) & MASK64


def _xxh_merge(acc, val):
    val = _xxh_round(0, val)
    acc ^= val
    return (acc * _XXH_P1 + _XXH_P4) & MASK64


def xxhash64(buf, seed=0):
    n = len(buf)
    i = 0
    if n >= 32:
        v1 = (seed + _XXH_P1 + _XXH_P2) & MASK64
        v2 = (seed + _XXH_P2) & MASK64
        v3 = seed & MASK64
        v4 = (seed - _XXH_P1) & MASK64
        while i + 32 <= n:
            v1 = _xxh_round(v1, int.from_bytes(bytes(buf[i:i + 8]), "little"))
            v2 = _xxh_round(v2, int.from_bytes(bytes(buf[i + 8:i + 16]), "little"))
            v3 = _xxh_round(v3, int.from_bytes(bytes(buf[i + 16:i + 24]), "little"))
            v4 = _xxh_round(v4, int.from_bytes(bytes(buf[i + 24:i + 32]), "little"))
            i += 32
        h = (_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18)) & MASK64
        h = _xxh_merge(h, v1)
        h = _xxh_merge(h, v2)
        h = _xxh_merge(h, v3)
        h = _xxh_merge(h, v4)
    else:
        h = (seed + _XXH_P5) & MASK64
    h = (h + n) & MASK64
    while i + 8 <= n:
        k1 = _xxh_round(0, int.from_bytes(bytes(buf[i:i + 8]), "little"))
        h = _rotl64(h ^ k1, 27)
        h = (h * _XXH_P1 + _XXH_P4) & MASK64
        i += 8
    if i + 4 <= n:
        h ^= (int.from_bytes(bytes(buf[i:i + 4]), "little") * _XXH_P1) & MASK64
        h = _rotl64(h, 23)
        h = (h * _XXH_P2 + _XXH_P3) & MASK64
        i += 4
    while i < n:
        h ^= (buf[i] * _XXH_P5) & MASK64
        h = (_rotl64(h, 11) * _XXH_P1) & MASK64
        i += 1
    h ^= h >> 33
    h = (h * _XXH_P2) & MASK64
    h ^= h >> 29
    h = (h * _XXH_P3) & MASK64
    h ^= h >> 32
    return h


# -- LZ4 block format (mirrors stdlib/lz4.ltl) ------------------------------

_LZ4_MINMATCH = 4
_LZ4_HASH_BITS = 12
_LZ4_HASH_SIZE = 4096
_LZ4_HASH_MASK = 4095
_LZ4_MF_LIMIT = 12
_LZ4_LAST_LITS = 5
_LZ4_MAXD = 65535


def _lz4_hash4(buf, i):
    v = buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)
    return ((v * 2654435761) >> (32 - _LZ4_HASH_BITS)) & _LZ4_HASH_MASK


def lz4_compress(src):
    n = len(src)
    out = bytearray()

    def emit_len(v):
        while v >= 255:
            out.append(255)
            v -= 255
        out.append(v)

    anchor = 0
    i = 0
    if n < _LZ4_MF_LIMIT + _LZ4_LAST_LITS:
        lit_len = n
        if lit_len >= 15:
            out.append(0xf0)
            emit_len(lit_len - 15)
        else:
            out.append((lit_len << 4) & 0xff)
        out.extend(src)
        return bytes(out)
    htab = [-1] * _LZ4_HASH_SIZE
    end_limit = n - _LZ4_MF_LIMIT - _LZ4_LAST_LITS
    while i <= end_limit:
        hv = _lz4_hash4(src, i)
        ref_pos = htab[hv]
        htab[hv] = i
        if (ref_pos >= 0 and i - ref_pos <= _LZ4_MAXD
                and src[ref_pos] == src[i]
                and src[ref_pos + 1] == src[i + 1]
                and src[ref_pos + 2] == src[i + 2]
                and src[ref_pos + 3] == src[i + 3]):
            mlen = 4
            while i + mlen < n - _LZ4_LAST_LITS and src[ref_pos + mlen] == src[i + mlen]:
                mlen += 1
            lit_len = i - anchor
            mlen_t = mlen - _LZ4_MINMATCH
            t_lit = 15 if lit_len > 15 else lit_len
            t_m = 15 if mlen_t > 15 else mlen_t
            out.append(((t_lit << 4) | t_m) & 0xff)
            if lit_len >= 15:
                emit_len(lit_len - 15)
            out.extend(src[anchor:i])
            off = i - ref_pos
            out.append(off & 0xff)
            out.append((off >> 8) & 0xff)
            if mlen_t >= 15:
                emit_len(mlen_t - 15)
            i += mlen
            anchor = i
        else:
            i += 1
    lit_len = n - anchor
    if lit_len >= 15:
        out.append(0xf0)
        emit_len(lit_len - 15)
    else:
        out.append((lit_len << 4) & 0xff)
    out.extend(src[anchor:])
    return bytes(out)


def lz4_decompress(src):
    n = len(src)
    out = bytearray()
    i = 0
    while i < n:
        tok = src[i]
        i += 1
        lit_len = (tok >> 4) & 0x0f
        if lit_len == 15:
            while True:
                b = src[i]
                i += 1
                lit_len += b
                if b != 255:
                    break
        out.extend(src[i:i + lit_len])
        i += lit_len
        if i >= n:
            return bytes(out)
        off = src[i] | (src[i + 1] << 8)
        i += 2
        mlen = tok & 0x0f
        if mlen == 15:
            while True:
                b2 = src[i]
                i += 1
                mlen += b2
                if b2 != 255:
                    break
        mlen += _LZ4_MINMATCH
        start = len(out) - off
        for m in range(mlen):
            out.append(out[start + m])
    return bytes(out)


# -- ChaCha20 (RFC 8439, mirrors stdlib/chacha20.ltl) -----------------------

_CC_MASK32 = 0xFFFFFFFF


def _u32(x):
    return x & _CC_MASK32


def _rotl32(v, r):
    v &= _CC_MASK32
    return ((v << r) | (v >> (32 - r))) & _CC_MASK32


def _cc_read_u32_le(buf, i):
    return buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)


def _cc_quarter_round(s, a, b, c, d):
    s[a] = _u32(s[a] + s[b]); s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = _u32(s[c] + s[d]); s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = _u32(s[a] + s[b]); s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = _u32(s[c] + s[d]); s[b] = _rotl32(s[b] ^ s[c], 7)


def chacha20_block(key, nonce, counter):
    s = [
        0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
        _cc_read_u32_le(key, 0), _cc_read_u32_le(key, 4),
        _cc_read_u32_le(key, 8), _cc_read_u32_le(key, 12),
        _cc_read_u32_le(key, 16), _cc_read_u32_le(key, 20),
        _cc_read_u32_le(key, 24), _cc_read_u32_le(key, 28),
        counter & _CC_MASK32,
        _cc_read_u32_le(nonce, 0), _cc_read_u32_le(nonce, 4), _cc_read_u32_le(nonce, 8),
    ]
    w = list(s)
    for _ in range(10):
        _cc_quarter_round(w, 0, 4, 8, 12)
        _cc_quarter_round(w, 1, 5, 9, 13)
        _cc_quarter_round(w, 2, 6, 10, 14)
        _cc_quarter_round(w, 3, 7, 11, 15)
        _cc_quarter_round(w, 0, 5, 10, 15)
        _cc_quarter_round(w, 1, 6, 11, 12)
        _cc_quarter_round(w, 2, 7, 8, 13)
        _cc_quarter_round(w, 3, 4, 9, 14)
    out = bytearray()
    for k in range(16):
        v = _u32(w[k] + s[k])
        out += bytes((v & 0xff, (v >> 8) & 0xff, (v >> 16) & 0xff, (v >> 24) & 0xff))
    return bytes(out)


def chacha20_xor(key, nonce, initial_counter, data):
    n = len(data)
    out = bytearray(n)
    i = 0
    counter = initial_counter
    while i < n:
        ks = chacha20_block(key, nonce, counter)
        take = 64 if n - i >= 64 else n - i
        for j in range(take):
            out[i + j] = data[i + j] ^ ks[j]
        i += 64
        counter += 1
    return bytes(out)


# -- Aho-Corasick (mirrors stdlib/aho_corasick.ltl) -------------------------

def _ac_new_node(auto):
    auto["goto"].append({})
    auto["fail"].append(0)
    auto["output"].append([])


def aho_build(patterns):
    auto = {"goto": [], "fail": [], "output": [], "patterns": patterns}
    _ac_new_node(auto)
    for pi, p in enumerate(patterns):
        node = 0
        for ch in p:
            c = ord(ch)
            children = auto["goto"][node]
            if c in children:
                node = children[c]
            else:
                _ac_new_node(auto)
                new_id = len(auto["goto"]) - 1
                auto["goto"][node][c] = new_id
                node = new_id
        auto["output"][node].append(pi)
    queue = []
    for kk, child in auto["goto"][0].items():
        auto["fail"][child] = 0
        queue.append(child)
    qi = 0
    while qi < len(queue):
        u = queue[qi]
        qi += 1
        for c, v in list(auto["goto"][u].items()):
            queue.append(v)
            f = auto["fail"][u]
            while f > 0 and c not in auto["goto"][f]:
                f = auto["fail"][f]
            fallback = 0
            if c in auto["goto"][f] and auto["goto"][f][c] != v:
                fallback = auto["goto"][f][c]
            auto["fail"][v] = fallback
            auto["output"][v] = auto["output"][v] + auto["output"][fallback]
    return auto


def aho_find_all(auto, text):
    hits = []
    node = 0
    goto = auto["goto"]
    fail = auto["fail"]
    output = auto["output"]
    for i, ch in enumerate(text):
        c = ord(ch)
        while node > 0 and c not in goto[node]:
            node = fail[node]
        if c in goto[node]:
            node = goto[node][c]
        for pid in output[node]:
            hits.append((pid, i + 1))
    return hits


# -- LSD radix sort for u32 (mirrors stdlib/radix_sort.ltl) -----------------

def radix_sort_u32(xs):
    for shift in (0, 8, 16, 24):
        counts = [0] * 256
        for v in xs:
            counts[(v >> shift) & 0xff] += 1
        total = 0
        for b in range(256):
            c = counts[b]
            counts[b] = total
            total += c
        out = [0] * len(xs)
        for v in xs:
            k = (v >> shift) & 0xff
            out[counts[k]] = v
            counts[k] += 1
        xs = out
    return xs


def _make_text_chunk():
    alphabet = "abcdefghijklmnoqrstuvwxyz0123456789"
    n_alpha = len(alphabet)
    parts = []
    st = 12345
    for seg in range(16):
        for _ in range(59):
            st = (st * 1103515245 + 12345) & 0x7fffffff
            parts.append(alphabet[st % n_alpha])
        parts.append("p%04d" % ((seg * 61) % 1000))
    return "".join(parts)


def bench_xxhash64():
    buf = repeat_bytes(base_bytes(), 2097152)
    return str(xxhash64(buf, 0))


def bench_lz4():
    data = repeat_bytes(base_bytes(), 4194304)
    packed = lz4_compress(data)
    back = lz4_decompress(packed)
    return (f"clen={len(packed)} dlen={len(back)} "
            f"fnv_c={fnv1a64(packed)} fnv_d={fnv1a64(back)}")


def bench_chacha20():
    key = repeat_bytes([1, 2, 3, 4, 5, 6, 7, 8], 32)
    nonce = repeat_bytes([9, 10, 11, 12], 12)
    data = repeat_bytes(base_bytes(), 1048576)
    ct = chacha20_xor(key, nonce, 1, data)
    return f"len={len(ct)} fnv={fnv1a64(ct)}"


def bench_aho_corasick():
    pats = ["p%04d" % i for i in range(1000)]
    auto = aho_build(pats)
    text = _make_text_chunk()
    while len(text) < 1048576:
        text = text + text
    hits = aho_find_all(auto, text)
    acc = 0
    for pid, end in hits:
        acc = (acc * 131 + pid) % HIT_MOD
        acc = (acc * 131 + end) % HIT_MOD
    return f"hits={len(hits)} hash={acc}"


def bench_radix_sort_u32():
    n = 100000
    xs = [0] * n
    x = 12345
    for i in range(n):
        x = (x * 1103515245 + 12345) & 0xffffffff
        xs[i] = x
    ordered = radix_sort_u32(xs)
    return (f"n={len(ordered)} fnv={fnv1a64_u32(ordered)} "
            f"min={ordered[0]} max={ordered[n - 1]}")


BENCHMARKS.update({
    "xxhash64": bench_xxhash64,
    "lz4": bench_lz4,
    "chacha20": bench_chacha20,
    "aho_corasick": bench_aho_corasick,
    "radix_sort_u32": bench_radix_sort_u32,
})


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
