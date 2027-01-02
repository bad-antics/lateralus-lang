"""Python reference implementations matching benchmarks/src/*.ltl exactly.

Old benches (fib/sieve/mandelbrot/nbody/binary_trees) print a plain number.
Stdlib benches (xxhash64_2mb / lz4_roundtrip_4mb / chacha20_1mb /
aho_corasick_1mb / radix_sort_u32_100k) print one canonical deterministic
summary line each — byte-identical across the lateralus, lateralus-c99,
python and node backends (that is what the harness correctness check
enforces).

Input construction (shared contract, see bench-ingest-notes.md):
  * PRNG  : xorshift64 (Marsaglia), full 64-bit state, masked each step.
            xs_step(st): st ^= (st<<13)&M64; st ^= st>>7; st ^= (st<<17)&M64
  * bytes : byte(p) = low 8 bits of the (p+1)-th step output.
  * digests: FNV-1a 64 (offset basis 0xCBF29CE484222325, prime
            0x100000001B3) folded over the emitted bytes in order.
"""
import math
import sys

M64 = (1 << 64) - 1
M32 = (1 << 32) - 1
FNV_OFF = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3

# Per-bench PRNG seeds (documented in the results meta line).
SEED_XXH = 0x20261228          # xxhash64_2mb data stream
SEED_CC = 0x0BADF00DDEADBEEF   # chacha20_1mb key/nonce + plaintext stream
SEED_LZ4 = 0x123456789ABCDEF0  # lz4_roundtrip_4mb source stream
SEED_AHO_T = 0x0A4043C0DE      # aho_corasick_1mb text stream
SEED_AHO_P = 0x9E3779B97F4A7C15  # aho pattern reseed base
KMIX_AHO = 0xD1B54A32D192ED03    # aho pattern reseed multiplier
SEED_RADIX = 0x0A11CE5EED1234   # radix_sort_u32_100k key stream

XXH_P1 = 0x9E3779B185EBCA87
XXH_P2 = 0xC2B2AE3D27D4EB4F
XXH_P3 = 0x165667B19E3779F9
XXH_P4 = 0x85EBCA77C2B2AE63
XXH_P5 = 0x27D4EB2F165667C5


def xs_step(st):
    """xorshift64, one step (matches the .ltl xs_step exactly)."""
    st ^= (st << 13) & M64
    st ^= st >> 7
    st ^= (st << 17) & M64
    return st & M64


def byte_stream(seed, n):
    """Deterministic n-byte stream from xorshift64 (low byte of each step)."""
    out = bytearray(n)
    st = seed
    for i in range(n):
        st = xs_step(st)
        out[i] = st & 0xFF
    return out


def fnv_upd(h, b):
    return ((h ^ b) * FNV_PRIME) & M64


def fnv64(data):
    h = FNV_OFF
    for b in data:
        h = fnv_upd(h, b)
    return h


def hex16(v):
    return "0x%016x" % (v & M64)


# ── xxhash64 (port of stdlib/xxhash.ltl hash64 — Cyan4973 XXH64) ─────────

def _xxh_rotl64(v, r):
    v &= M64
    return ((v << r) | (v >> (64 - r))) & M64


def _xxh_round(acc, val):
    acc = (acc + (val * XXH_P2)) & M64
    acc = _xxh_rotl64(acc, 31)
    return (acc * XXH_P1) & M64


def _xxh_merge(acc, val):
    val = _xxh_round(0, val)
    acc = (acc ^ val) & M64
    return ((acc * XXH_P1) + XXH_P4) & M64


def xxh64(buf, seed=0):
    """XXH64 over a bytes-like buffer; mirrors stdlib/xxhash.ltl."""
    n = len(buf)
    i = 0
    if n >= 32:
        v1 = (seed + XXH_P1 + XXH_P2) & M64
        v2 = (seed + XXH_P2) & M64
        v3 = (seed + 0) & M64
        v4 = (seed - XXH_P1) & M64
        while i + 32 <= n:
            v1 = _xxh_round(v1, int.from_bytes(buf[i:i + 8], "little"))
            v2 = _xxh_round(v2, int.from_bytes(buf[i + 8:i + 16], "little"))
            v3 = _xxh_round(v3, int.from_bytes(buf[i + 16:i + 24], "little"))
            v4 = _xxh_round(v4, int.from_bytes(buf[i + 24:i + 32], "little"))
            i += 32
        h = (_xxh_rotl64(v1, 1) + _xxh_rotl64(v2, 7)
             + _xxh_rotl64(v3, 12) + _xxh_rotl64(v4, 18)) & M64
        h = _xxh_merge(h, v1)
        h = _xxh_merge(h, v2)
        h = _xxh_merge(h, v3)
        h = _xxh_merge(h, v4)
    else:
        h = (seed + XXH_P5) & M64
    h = (h + n) & M64
    while i + 8 <= n:
        k1 = _xxh_round(0, int.from_bytes(buf[i:i + 8], "little"))
        h = _xxh_rotl64(h ^ k1, 27)
        h = ((h * XXH_P1) + XXH_P4) & M64
        i += 8
    if i + 4 <= n:
        k = int.from_bytes(buf[i:i + 4], "little")
        h = (h ^ ((k * XXH_P1) & M64)) & M64
        h = _xxh_rotl64(h, 23)
        h = ((h * XXH_P2) + XXH_P3) & M64
        i += 4
    while i < n:
        h = (h ^ ((buf[i] * XXH_P5) & M64)) & M64
        h = (_xxh_rotl64(h, 11) * XXH_P1) & M64
        i += 1
    h ^= h >> 33
    h = (h * XXH_P2) & M64
    h ^= h >> 29
    h = (h * XXH_P3) & M64
    h ^= h >> 32
    return h


def bench_xxhash64_2mb():
    n = 2097152  # 2 MiB
    data = byte_stream(SEED_XXH, n)
    h = xxh64(data, 0)
    return "xxhash64=%s over %d bytes" % (hex16(h), n)


# ── lz4 block codec (port of stdlib/lz4.ltl — same framing exactly) ──────

LZ4_MINMATCH = 4
LZ4_HASH_BITS = 12
LZ4_HASH_SIZE = 1 << LZ4_HASH_BITS
LZ4_HASH_MASK = LZ4_HASH_SIZE - 1
LZ4_MF_LIMIT = 12
LZ4_LAST_LITS = 5
LZ4_MAXD = 65535


def _lz4_hash4(buf, i):
    v = buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)
    return ((v * 2654435761) >> (32 - LZ4_HASH_BITS)) & LZ4_HASH_MASK


def _emit_var_len(out, v):
    while v >= 255:
        out.append(255)
        v -= 255
    out.append(v)


def lz4_compress(src):
    n = len(src)
    out = bytearray()
    anchor = 0
    i = 0
    if n < LZ4_MF_LIMIT + LZ4_LAST_LITS:
        lit_len = n
        if lit_len >= 15:
            out.append(0xF0)
            _emit_var_len(out, lit_len - 15)
        else:
            out.append((lit_len << 4) & 0xFF)
        out.extend(src[:n])
        return bytes(out)
    htab = [-1] * LZ4_HASH_SIZE
    end_limit = n - LZ4_MF_LIMIT - LZ4_LAST_LITS
    while i <= end_limit:
        hv = _lz4_hash4(src, i)
        ref_pos = htab[hv]
        htab[hv] = i
        if (ref_pos >= 0 and i - ref_pos <= LZ4_MAXD
                and src[ref_pos] == src[i]
                and src[ref_pos + 1] == src[i + 1]
                and src[ref_pos + 2] == src[i + 2]
                and src[ref_pos + 3] == src[i + 3]):
            mlen = 4
            while i + mlen < n - LZ4_LAST_LITS and src[ref_pos + mlen] == src[i + mlen]:
                mlen += 1
            lit_len = i - anchor
            mlen_t = mlen - LZ4_MINMATCH
            t_lit = lit_len if lit_len <= 15 else 15
            t_m = mlen_t if mlen_t <= 15 else 15
            out.append(((t_lit << 4) | t_m) & 0xFF)
            if lit_len >= 15:
                _emit_var_len(out, lit_len - 15)
            out.extend(src[anchor:anchor + lit_len])
            off = i - ref_pos
            out.append(off & 0xFF)
            out.append((off >> 8) & 0xFF)
            if mlen_t >= 15:
                _emit_var_len(out, mlen_t - 15)
            i += mlen
            anchor = i
        else:
            i += 1
    lit_len = n - anchor
    if lit_len >= 15:
        out.append(0xF0)
        _emit_var_len(out, lit_len - 15)
    else:
        out.append((lit_len << 4) & 0xFF)
    out.extend(src[anchor:anchor + lit_len])
    return bytes(out)


def lz4_decompress(src):
    n = len(src)
    out = bytearray()
    i = 0
    while i < n:
        tok = src[i]
        i += 1
        lit_len = (tok >> 4) & 0x0F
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
            break
        off = src[i] | (src[i + 1] << 8)
        i += 2
        mlen = tok & 0x0F
        if mlen == 15:
            while True:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += LZ4_MINMATCH
        start = len(out) - off
        for m in range(mlen):
            out.append(out[start + m])
    return bytes(out)


def bench_lz4_roundtrip_4mb():
    n = 4194304  # 4 MiB
    src = byte_stream(SEED_LZ4, n)
    comp = lz4_compress(src)
    dec = lz4_decompress(comp)
    rt = 1 if dec == src else 0
    return "lz4 rt=%d len=%d comp=%d cdigest=%s" % (rt, n, len(comp), hex16(fnv64(comp)))


# ── ChaCha20 (RFC 8439; mirrors stdlib/chacha20.ltl block()/xor()) ───────

def _cc_rotl32(v, r):
    v &= M32
    return ((v << r) | (v >> (32 - r))) & M32


def _cc_qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & M32
    s[d] = _cc_rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & M32
    s[b] = _cc_rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & M32
    s[d] = _cc_rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & M32
    s[b] = _cc_rotl32(s[b] ^ s[c], 7)


def cc_block(key, nonce, counter):
    """64-byte keystream block. key: 32 bytes, nonce: 12 bytes."""
    kw = [int.from_bytes(key[i * 4:i * 4 + 4], "little") for i in range(8)]
    nw = [int.from_bytes(nonce[i * 4:i * 4 + 4], "little") for i in range(3)]
    s = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
    s += kw + [counter & M32] + nw
    w = s[:]
    for _ in range(10):
        _cc_qr(w, 0, 4, 8, 12)
        _cc_qr(w, 1, 5, 9, 13)
        _cc_qr(w, 2, 6, 10, 14)
        _cc_qr(w, 3, 7, 11, 15)
        _cc_qr(w, 0, 5, 10, 15)
        _cc_qr(w, 1, 6, 11, 12)
        _cc_qr(w, 2, 7, 8, 13)
        _cc_qr(w, 3, 4, 9, 14)
    out = bytearray()
    for k in range(16):
        v = (w[k] + s[k]) & M32
        out += v.to_bytes(4, "little")
    return bytes(out)


def cc_xor(key, nonce, initial_counter, data):
    out = bytearray()
    n = len(data)
    i = 0
    counter = initial_counter
    while i < n:
        ks = cc_block(key, nonce, counter)
        take = min(64, n - i)
        for j in range(take):
            out.append(data[i + j] ^ ks[j])
        i += 64
        counter += 1
    return bytes(out)


def bench_chacha20_1mb():
    n = 1048576  # 1 MiB
    kn = byte_stream(SEED_CC, 44)
    key = bytes(kn[:32])
    nonce = bytes(kn[32:44])
    pt = byte_stream(SEED_CC, n)
    ct = cc_xor(key, nonce, 1, pt)  # initial counter = 1 (RFC 8439 convention)
    ct8 = ct[:8].hex()
    return "chacha20 len=%d ct8=%s digest=%s" % (n, ct8, hex16(fnv64(ct)))


# ── Aho-Corasick (mirrors stdlib/aho_corasick.ltl build()/find_all()) ────

AHO_TEXT_N = 1048576   # 1 MiB of text
AHO_PATS = 1000
AHO_ALPHA = 4          # pattern/text alphabet: 'a'..'d' (bytes 97..100)


def aho_pattern(pi):
    """Deterministic pattern pi: length 8 + (pi % 9), bytes over 'a'..'d'.

    Reseeded per pattern: st0 = SEED_AHO_P ^ ((pi+1) * KMIX_AHO), then
    byte j = 97 + (low 2 bits of the (j+1)-th xorshift step).
    """
    plen = 8 + (pi % 9)
    st = (SEED_AHO_P ^ ((pi + 1) * KMIX_AHO)) & M64
    out = []
    for _ in range(plen):
        st = xs_step(st)
        out.append(97 + (st & (AHO_ALPHA - 1)))
    return out


def aho_text_byte_stream(n):
    st = SEED_AHO_T
    out = []
    for _ in range(n):
        st = xs_step(st)
        out.append(97 + (st & (AHO_ALPHA - 1)))
    return out


def bench_aho_corasick_1mb():
    patterns = [aho_pattern(pi) for pi in range(AHO_PATS)]
    text = aho_text_byte_stream(AHO_TEXT_N)

    # -- build trie (goto as dict per node, exactly like the stdlib) -------
    goto = [{}]
    fail = [0]
    output = [[]]
    for pi, p in enumerate(patterns):
        node = 0
        for c in p:
            children = goto[node]
            if c in children:
                node = children[c]
            else:
                goto.append({})
                fail.append(0)
                output.append([])
                new_id = len(goto) - 1
                children[c] = new_id
                node = new_id
        output[node] = output[node] + [pi]

    # -- BFS fail pointers + output merging (stdlib semantics) -------------
    queue = []
    for c, child in goto[0].items():
        fail[child] = 0
        queue.append(child)
    qi = 0
    while qi < len(queue):
        u = queue[qi]
        qi += 1
        for c, v in goto[u].items():
            queue.append(v)
            f = fail[u]
            while f > 0 and c not in goto[f]:
                f = fail[f]
            fallback = 0
            if c in goto[f] and goto[f][c] != v:
                fallback = goto[f][c]
            fail[v] = fallback
            output[v] = output[v] + output[fallback]

    # -- stream the text, count hits (stdlib find_all semantics) -----------
    hits = 0
    first_at = -1
    h = FNV_OFF
    node = 0
    for i, c in enumerate(text):
        while node > 0 and c not in goto[node]:
            node = fail[node]
        if c in goto[node]:
            node = goto[node][c]
        for pid in output[node]:
            hits += 1
            if first_at < 0:
                first_at = i + 1
            end = i + 1
            h = fnv_upd(h, pid & 0xFF)
            h = fnv_upd(h, (pid >> 8) & 0xFF)
            h = fnv_upd(h, end & 0xFF)
            h = fnv_upd(h, (end >> 8) & 0xFF)
            h = fnv_upd(h, (end >> 16) & 0xFF)
            h = fnv_upd(h, (end >> 24) & 0xFF)
    return "aho hits=%d first_at=%d digest=%s" % (hits, first_at, hex16(h))


# ── LSD radix sort on u32 (mirrors stdlib/radix_sort.ltl) ────────────────

RADIX_N = 100000


def bench_radix_sort_u32_100k():
    keys = []
    st = SEED_RADIX
    for _ in range(RADIX_N):
        st = xs_step(st)
        keys.append((st >> 32) & M32)

    a = keys
    b = [0] * RADIX_N
    for shift in (0, 8, 16, 24):
        cnt = [0] * 256
        for v in a:
            cnt[(v >> shift) & 0xFF] += 1
        pos = [0] * 256
        tot = 0
        for k in range(256):
            pos[k] = tot
            tot += cnt[k]
        for v in a:
            k = (v >> shift) & 0xFF
            b[pos[k]] = v
            pos[k] += 1
        a, b = b, a

    ok = 1
    for i in range(1, RADIX_N):
        if a[i - 1] > a[i]:
            ok = 0
            break
    h = FNV_OFF
    for v in a:
        h = fnv_upd(h, v & 0xFF)
        h = fnv_upd(h, (v >> 8) & 0xFF)
        h = fnv_upd(h, (v >> 16) & 0xFF)
        h = fnv_upd(h, (v >> 24) & 0xFF)
    return "radix ok=%d n=%d first=%d last=%d digest=%s" % (
        ok, RADIX_N, a[0], a[-1], hex16(h))


# ── old benches (unchanged) ───────────────────────────────────────────────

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
    # stdlib micro-benchmarks (canonical summary lines)
    "xxhash64_2mb": bench_xxhash64_2mb,
    "lz4_roundtrip_4mb": bench_lz4_roundtrip_4mb,
    "chacha20_1mb": bench_chacha20_1mb,
    "aho_corasick_1mb": bench_aho_corasick_1mb,
    "radix_sort_u32_100k": bench_radix_sort_u32_100k,
}

STDLIB_BENCHMARKS = [
    "xxhash64_2mb",
    "lz4_roundtrip_4mb",
    "chacha20_1mb",
    "aho_corasick_1mb",
    "radix_sort_u32_100k",
]


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())