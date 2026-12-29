"""
benchmarks/reference/stdlib_bench.py — Python reference for the stdlib micro-benchmarks.

Generated to mirror the Lateralus stdlib implementations byte-for-byte:
  * xxhash      → stdlib/xxhash.ltl        (XXH64)
  * lz4         → stdlib/lz4.ltl           (LZ4 block format)
  * chacha20    → stdlib/chacha20.ltl      (ChaCha20 stream)
  * aho_corasick → stdlib/aho_corasick.ltl  (multi-pattern matcher)
  * radix_sort  → stdlib/radix_sort.ltl    (LSD byte radix, 4 passes)

The data generators are shared with the Lateralus and Node references so all
three backends hash / compress / encrypt byte-identical inputs.
"""
from __future__ import annotations

import sys

MASK64 = 0xFFFFFFFFFFFFFFFF
MASK32 = 0xFFFFFFFF


# ============================================================== xxhash (XXH64)
XXH_P1 = 0x9E3779B185EBCA87
XXH_P2 = 0xC2B2AE3D27D4EB4F
XXH_P3 = 0x165667B19E3779F9
XXH_P4 = 0x85EBCA77C2B2AE63
XXH_P5 = 0x27D4EB2F165667C5


def _u64(x: int) -> int:
    return x & MASK64


def _rotl64(v: int, r: int) -> int:
    v2 = v & MASK64
    return _u64(((v2 << r) | (v2 >> (64 - r))))


def _rd_u64(buf, i):
    return (buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)
            | (buf[i + 4] << 32) | (buf[i + 5] << 40) | (buf[i + 6] << 48)
            | (buf[i + 7] << 56))


def _rd_u32(buf, i):
    return buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)


def _round64(acc: int, inp: int) -> int:
    acc = _u64(acc + _u64(inp * XXH_P2))
    acc = _rotl64(acc, 31)
    return _u64(acc * XXH_P1)


def _merge_round(acc: int, val: int) -> int:
    val = _round64(0, val)
    acc = acc ^ val
    return _u64(_u64(acc * XXH_P1) + XXH_P4)


def xxh64(buf, seed: int = 0) -> int:
    n = len(buf)
    h = 0
    i = 0
    if n >= 32:
        v1 = _u64(seed + XXH_P1 + XXH_P2)
        v2 = _u64(seed + XXH_P2)
        v3 = _u64(seed + 0)
        v4 = _u64(seed - XXH_P1)
        while i + 32 <= n:
            v1 = _round64(v1, _rd_u64(buf, i))
            v2 = _round64(v2, _rd_u64(buf, i + 8))
            v3 = _round64(v3, _rd_u64(buf, i + 16))
            v4 = _round64(v4, _rd_u64(buf, i + 24))
            i += 32
        h = _u64(_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18))
        h = _merge_round(h, v1)
        h = _merge_round(h, v2)
        h = _merge_round(h, v3)
        h = _merge_round(h, v4)
    else:
        h = _u64(seed + XXH_P5)
    h = _u64(h + n)
    while i + 8 <= n:
        k1 = _round64(0, _rd_u64(buf, i))
        h = _rotl64(h ^ k1, 27)
        h = _u64(_u64(h * XXH_P1) + XXH_P4)
        i += 8
    if i + 4 <= n:
        h = _u64(h ^ _u64(_rd_u32(buf, i) * XXH_P1))
        h = _rotl64(h, 23)
        h = _u64(_u64(h * XXH_P2) + XXH_P3)
        i += 4
    while i < n:
        h = _u64(h ^ _u64(buf[i] * XXH_P5))
        h = _u64(_rotl64(h, 11) * XXH_P1)
        i += 1
    h = h ^ (h >> 33)
    h = _u64(h * XXH_P2)
    h = h ^ (h >> 29)
    h = _u64(h * XXH_P3)
    h = h ^ (h >> 32)
    return h


# ==================================================================== lz4 block
LZ4_MINMATCH = 4
LZ4_HASH_BITS = 12
LZ4_HASH_SIZE = 4096
LZ4_HASH_MASK = 4095
LZ4_MF_LIMIT = 12
LZ4_LAST_LITS = 5
LZ4_MAXD = 65535


def _lz4_hash4(buf, i):
    v = buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)
    return ((v * 2654435761) >> (32 - LZ4_HASH_BITS)) & LZ4_HASH_MASK


def _lz4_emit_var_len(out, v):
    while v >= 255:
        out.append(255)
        v -= 255
    out.append(v)
    return out


def lz4_compress(src):
    """Mirror of stdlib/lz4.ltl `compress` — note the token bit layout is
    high nibble = literal length, low nibble = match length (minus MINMATCH),
    which is the Lateralus convention, not upstream LZ4's."""
    n = len(src)
    out = []
    anchor = 0
    i = 0
    if n < LZ4_MF_LIMIT + LZ4_LAST_LITS:
        lit_len = n
        if lit_len >= 15:
            out.append(0xF0)
            out = _lz4_emit_var_len(out, lit_len - 15)
        else:
            out.append((lit_len << 4) & 0xFF)
        out.extend(src)
        return out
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
            t_lit = 15 if lit_len > 15 else lit_len
            t_m = 15 if mlen_t > 15 else mlen_t
            out.append(((t_lit << 4) | t_m) & 0xFF)
            if lit_len >= 15:
                out = _lz4_emit_var_len(out, lit_len - 15)
            out.extend(src[anchor:i])
            off = i - ref_pos
            out.append(off & 0xFF)
            out.append((off >> 8) & 0xFF)
            if mlen_t >= 15:
                out = _lz4_emit_var_len(out, mlen_t - 15)
            i += mlen
            anchor = i
        else:
            i += 1
    lit_len = n - anchor
    if lit_len >= 15:
        out.append(0xF0)
        out = _lz4_emit_var_len(out, lit_len - 15)
    else:
        out.append((lit_len << 4) & 0xFF)
    out.extend(src[anchor:])
    return out


def lz4_decompress(src):
    """Mirror of stdlib/lz4.ltl `decompress`."""
    n = len(src)
    out = []
    i = 0
    while i < n:
        tok = src[i]
        i += 1
        lit_len = (tok >> 4) & 0x0F
        if lit_len == 15:
            more = True
            while more:
                b = src[i]
                i += 1
                lit_len += b
                if b != 255:
                    more = False
        out.extend(src[i:i + lit_len])
        i += lit_len
        if i >= n:
            return out
        off = src[i] | (src[i + 1] << 8)
        i += 2
        mlen = tok & 0x0F
        if mlen == 15:
            more2 = True
            while more2:
                b2 = src[i]
                i += 1
                mlen += b2
                if b2 != 255:
                    more2 = False
        mlen += LZ4_MINMATCH
        start = len(out) - off
        for m in range(mlen):
            out.append(out[start + m])
    return out


# ===================================================================== chacha20
CC_CONST = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)


def _rotl32(v: int, r: int) -> int:
    return ((v << r) | (v >> (32 - r))) & MASK32


def _rd_u32(buf, i):
    return (buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)) & MASK32


def _u32_to_le(v: int):
    return [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >> 24) & 255]


def _quarter_round(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & MASK32
    s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & MASK32
    s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & MASK32
    s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & MASK32
    s[b] = _rotl32(s[b] ^ s[c], 7)
    return s


def chacha20_block(key, nonce, counter):
    state = list(CC_CONST)
    state += [_rd_u32(key, i * 4) for i in range(8)]
    state.append(counter & MASK32)
    state += [_rd_u32(nonce, i * 4) for i in range(3)]
    working = list(state)
    for _ in range(10):
        working = _quarter_round(working, 0, 4, 8, 12)
        working = _quarter_round(working, 1, 5, 9, 13)
        working = _quarter_round(working, 2, 6, 10, 14)
        working = _quarter_round(working, 3, 7, 11, 15)
        working = _quarter_round(working, 0, 5, 10, 15)
        working = _quarter_round(working, 1, 6, 11, 12)
        working = _quarter_round(working, 2, 7, 8, 13)
        working = _quarter_round(working, 3, 4, 9, 14)
    out = []
    for i in range(16):
        out += _u32_to_le((working[i] + state[i]) & MASK32)
    return out


def chacha20_xor(key, nonce, initial_counter, data):
    out = []
    n = len(data)
    i = 0
    counter = initial_counter
    while i < n:
        ks = chacha20_block(key, nonce, counter)
        take = 64
        if n - i < 64:
            take = n - i
        for j in range(take):
            out.append(data[i + j] ^ ks[j])
        i += 64
        counter += 1
    return out


# ================================================================= aho-corasick
def ac_build(patterns):
    """Mirror of stdlib/aho_corasick.ltl `build` — parallel lists indexed by node id."""
    goto = [{}]
    fail = [0]
    output = [[]]
    for pi, pat in enumerate(patterns):
        node = 0
        for ch in pat:
            b = ord(ch)
            if b in goto[node]:
                node = goto[node][b]
            else:
                goto.append({})
                fail.append(0)
                output.append([])
                new_id = len(goto) - 1
                goto[node][b] = new_id
                node = new_id
        output[node] = output[node] + [pi]
    # BFS fail links
    queue = []
    for kk in list(goto[0].keys()):
        child = goto[0][kk]
        fail[child] = 0
        queue.append(child)
    while queue:
        u = queue.pop(0)
        for c in list(goto[u].keys()):
            v = goto[u][c]
            queue.append(v)
            f = fail[u]
            while f > 0 and (c not in goto[f]):
                f = fail[f]
            fallback = 0
            if c in goto[f] and goto[f][c] != v:
                fallback = goto[f][c]
            fail[v] = fallback
            output[v] = output[v] + output[fallback]
    return {"goto": goto, "fail": fail, "output": output}


def ac_find_all(auto, text: str):
    """Mirror of stdlib/aho_corasick.ltl `find_all` — returns [[pattern_id, end_exclusive], ...]."""
    hits = []
    node = 0
    for i, ch in enumerate(text):
        c = ord(ch)
        while node > 0 and (c not in auto["goto"][node]):
            node = auto["fail"][node]
        if c in auto["goto"][node]:
            node = auto["goto"][node][c]
        for pid in auto["output"][node]:
            hits.append([pid, i + 1])
    return hits


# =================================================================== radix sort
def radix_sort_u32(xs):
    """Mirror of stdlib/radix_sort.ltl `radix_sort_u32` — 4-pass LSD byte radix."""
    if not xs:
        return []
    arr = list(xs)
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for v in arr:
            buckets[(v >> shift) & 255].append(v)
        arr = [v for b in buckets for v in b]
    return arr


# ============================================================ shared data inputs
def make_data(n: int):
    """LCG byte stream — identical in all three backends."""
    out = bytearray(n)
    x = 12345
    for i in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out[i] = x & 255
    return list(out)


def make_key():
    return [i * 7 + 3 for i in range(32)]


def make_nonce():
    return [i * 11 + 5 for i in range(12)]


def make_patterns():
    return ["he", "she", "his", "hers", "the", "there", "his", "she's", "shed", "her"]


def make_text():
    return "ushers " * 200


def make_keys(n: int):
    out = []
    x = 2463534242
    for _ in range(n):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x & 0xFFFFFFFF)
    return out


def checksum(xs):
    s = 0
    for x in xs:
        s = (s + x) & 0xFFFFFFFF
    return s


def checksum_hits(hits):
    s = 0
    for pid, end in hits:
        s = (s + pid * 31 + end) & 0xFFFFFFFF
    return s


# ================================================================ the benchmarks
def bench_xxhash64(n):
    return xxh64(make_data(n), 0)


def bench_lz4(n):
    src = make_data(n)
    packed = lz4_compress(src)
    back = lz4_decompress(packed)
    return [len(src), len(packed), checksum(back)]


def bench_chacha20(n):
    key = make_key()
    nonce = make_nonce()
    plain = make_data(n)
    cipher = chacha20_xor(key, nonce, 0, plain)
    back = chacha20_xor(key, nonce, 0, cipher)
    return [len(cipher), checksum(back), cipher[0], cipher[1]]


def bench_aho():
    patterns = make_patterns()
    text = make_text()
    auto = ac_build(patterns)
    hits = ac_find_all(auto, text)
    return [len(hits), checksum_hits(hits)]


def bench_radix(n):
    xs = make_keys(n)
    srt = radix_sort_u32(xs)
    return [len(srt), srt[0], srt[-1], checksum(srt)]


BENCHMARKS = {
    "xxhash": lambda: bench_xxhash64(XXHASH_N),
    "lz4": lambda: bench_lz4(LZ4_N),
    "chacha20": lambda: bench_chacha20(CHACHA_N),
    "aho": bench_aho,
    "radix": lambda: bench_radix(RADIX_N),
}

# 数据规模 —— 三端必须一致。
# 注意:Lateralus 的 tree-walking 解释器在单次运行里有 60s 硬上限
# (lateralus_lang/compiler.py: timeout=60),所以规模按解释器能跑完来定。
# 实测:上面的规模在解释器里约需 55s,余量太小;这里减半留出余量。
XXHASH_N = 32768
LZ4_N = 65536
CHACHA_N = 32768
RADIX_N = 100000

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "xxhash"
    print(BENCHMARKS[name]())
