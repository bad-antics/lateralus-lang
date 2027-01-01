#!/usr/bin/env python3
"""Reference implementations for the stdlib micro-benchmarks (Python side).

Implements XXH64, LZ4 block compress/decompress, ChaCha20 (RFC 8439),
Aho-Corasick, and a radix-sort checksum in pure Python, generating exactly
the same inputs as the Lateralus benchmarks (see benchmarks/src/stdlib_*.ltl)
so the harness can cross-check outputs byte-for-byte.
"""
import struct
import sys

MASK64 = (1 << 64) - 1

def byte_at(i: int) -> int:
    return (((i * 2654435761) & 0xFFFFFFFF) >> 16) & 0xFF

def gen_bytes(n: int, offset: int = 0) -> bytes:
    return bytes(byte_at(i + offset) for i in range(n))

# ---------------------------------------------------------------- XXH64
_P1, _P2, _P3, _P4, _P5 = (11400714785074694791, 14029467366897019727,
                           1609587929392839161, 9650029242287828579,
                           2870177450012600261)

def _rotl64(x, r):
    return ((x << r) | (x >> (64 - r))) & MASK64

def _round64(acc, inp):
    acc = (acc + inp * _P2) & MASK64
    acc = _rotl64(acc, 31)
    return (acc * _P1) & MASK64

def _merge(acc, val):
    val = _round64(0, val)
    acc ^= val
    return (acc * _P1 + _P4) & MASK64

def xxh64(data: bytes, seed: int = 0) -> int:
    n = len(data)
    i = 0
    if n >= 32:
        v1 = (seed + _P1 + _P2) & MASK64
        v2 = (seed + _P2) & MASK64
        v3 = seed & MASK64
        v4 = (seed - _P1) & MASK64
        while i + 32 <= n:
            v1 = _round64(v1, struct.unpack_from('<Q', data, i)[0])
            v2 = _round64(v2, struct.unpack_from('<Q', data, i + 8)[0])
            v3 = _round64(v3, struct.unpack_from('<Q', data, i + 16)[0])
            v4 = _round64(v4, struct.unpack_from('<Q', data, i + 24)[0])
            i += 32
        h = (_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18)) & MASK64
        h = _merge(h, v1); h = _merge(h, v2); h = _merge(h, v3); h = _merge(h, v4)
    else:
        h = (seed + _P5) & MASK64
    h = (h + n) & MASK64
    while i + 8 <= n:
        k = _round64(0, struct.unpack_from('<Q', data, i)[0])
        h ^= k
        h = (_rotl64(h, 27) * _P1 + _P4) & MASK64
        i += 8
    if i + 4 <= n:
        h ^= (struct.unpack_from('<I', data, i)[0] * _P1) & MASK64
        h = (_rotl64(h, 23) * _P2 + _P3) & MASK64
        i += 4
    while i < n:
        h ^= (data[i] * _P5) & MASK64
        h = (_rotl64(h, 11) * _P1) & MASK64
        i += 1
    h ^= h >> 33
    h = (h * _P2) & MASK64
    h ^= h >> 29
    h = (h * _P3) & MASK64
    h ^= h >> 32
    return h

def fnv1a_64(data) -> int:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) & MASK64
    return h

# ---------------------------------------------------------------- LZ4 block
def lz4_compress(src: bytes) -> bytes:
    n = len(src)
    out = bytearray()
    table = {}
    anchor = 0
    i = 0
    while i + 4 <= n:
        seq = src[i:i + 4]
        cand = table.get(seq, -1)
        table[seq] = i
        if cand >= 0 and i - cand <= 65535:
            # extend match
            mlen = 4
            while i + mlen < n and src[cand + mlen] == src[i + mlen]:
                mlen += 1
            lit_len = i - anchor
            mcode = mlen - 4
            token = (min(lit_len, 15) << 4) | min(mcode, 15)
            out.append(token)
            if lit_len >= 15:
                rem = lit_len - 15
                while rem >= 255:
                    out.append(255); rem -= 255
                out.append(rem)
            out += src[anchor:i]
            out += struct.pack('<H', i - cand)
            if mcode >= 15:
                rem = mcode - 15
                while rem >= 255:
                    out.append(255); rem -= 255
                out.append(rem)
            i += mlen
            anchor = i
        else:
            i += 1
    # last literals
    lit_len = n - anchor
    out.append(min(lit_len, 15) << 4)
    if lit_len >= 15:
        rem = lit_len - 15
        while rem >= 255:
            out.append(255); rem -= 255
        out.append(rem)
    out += src[anchor:]
    return bytes(out)

def lz4_decompress(src: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]; i += 1
        lit_len = token >> 4
        if lit_len == 15:
            while True:
                b = src[i]; i += 1
                lit_len += b
                if b != 255:
                    break
        out += src[i:i + lit_len]
        i += lit_len
        if i >= n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        mlen = token & 0xF
        if mlen == 15:
            while True:
                b = src[i]; i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4
        start = len(out) - offset
        for k in range(mlen):
            out.append(out[start + k])
    return bytes(out)

# ---------------------------------------------------------------- ChaCha20
def _rotl32(v, r):
    return (((v << r) & 0xFFFFFFFF) | (v >> (32 - r)))

def _quarter(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 7)

def chacha20_xor(key: bytes, nonce: bytes, counter: int, data: bytes) -> bytes:
    consts = b"expand 32-byte k"
    def u32le(b, o):
        return struct.unpack_from('<I', b, o)[0]
    state = [u32le(consts, 0), u32le(consts, 4), u32le(consts, 8), u32le(consts, 12),
             u32le(key, 0), u32le(key, 4), u32le(key, 8), u32le(key, 12),
             u32le(key, 16), u32le(key, 20), u32le(key, 24), u32le(key, 28),
             counter, u32le(nonce, 0), u32le(nonce, 4), u32le(nonce, 8)]
    out = bytearray()
    ctr = counter
    for off in range(0, len(data), 64):
        st = state[:]
        st[12] = ctr
        for _ in range(10):
            _quarter(st, 0, 4, 8, 12); _quarter(st, 1, 5, 9, 13)
            _quarter(st, 2, 6, 10, 14); _quarter(st, 3, 7, 11, 15)
            _quarter(st, 0, 5, 10, 15); _quarter(st, 1, 6, 11, 12)
            _quarter(st, 2, 7, 8, 13); _quarter(st, 3, 4, 9, 14)
        init = state[:]; init[12] = ctr
        block = b"".join(struct.pack('<I', (st[j] + init[j]) & 0xFFFFFFFF) for j in range(16))
        chunk = data[off:off + 64]
        out += bytes(x ^ y for x, y in zip(chunk, block))
        ctr += 1
    return bytes(out)

# ---------------------------------------------------------------- Aho-Corasick
def ac_find_all_count(patterns, text: str) -> int:
    goto = [{}]
    fail = [0]
    out = [[]]
    for pid, pat in enumerate(patterns):
        node = 0
        for ch in pat:
            if ch not in goto[node]:
                goto[node][ch] = len(goto)
                goto.append({}); fail.append(0); out.append([])
            node = goto[node][ch]
        out[node].append(pid)
    # BFS fail links
    from collections import deque
    q = deque()
    for ch, v in goto[0].items():
        fail[v] = 0
        q.append(v)
    while q:
        u = q.popleft()
        for ch, v in goto[u].items():
            q.append(v)
            f = fail[u]
            while f > 0 and ch not in goto[f]:
                f = fail[f]
            fail[v] = goto[f].get(ch, 0) if goto[f].get(ch, 0) != v else 0
            out[v] = out[v] + out[fail[v]]
    count = 0
    node = 0
    for ch in text:
        while node > 0 and ch not in goto[node]:
            node = fail[node]
        node = goto[node].get(ch, 0)
        count += len(out[node])
    return count

# ---------------------------------------------------------------- benchmarks
def bench_stdlib_xxhash():
    data = gen_bytes(2097152)
    print(xxh64(data, 0))

def bench_stdlib_lz4():
    block = gen_bytes(65536)
    data = block * 64
    restored = lz4_decompress(lz4_compress(data))
    print(len(restored))
    print(fnv1a_64(restored))

def bench_stdlib_chacha20():
    key = gen_bytes(32, 1000)
    nonce = gen_bytes(12, 2000)
    data = gen_bytes(1048576)
    print(fnv1a_64(chacha20_xor(key, nonce, 1, data)))

def bench_stdlib_radix_sort():
    keys = [(i * 2654435761) & 0xFFFFFFFF for i in range(100000)]
    keys.sort()
    h = 0
    for v in keys:
        h = (h * 1000003 + v % 100000) % 999999937
    print(h)
    print(keys[0])
    print(keys[99999])

def bench_stdlib_aho_corasick():
    patterns = [f"pat{p}" for p in range(1000)]
    parts = []
    g = 0
    for b in range(1024):
        for _ in range(1000):
            v = (g * 2654435761) & 0xFFFFFFFF
            parts.append(chr(97 + ((v >> 16) % 26)))
            g += 1
        parts.append(f"pat{b % 1000} ")
    text = "".join(parts)
    print(len(text))
    print(ac_find_all_count(patterns, text))

if __name__ == "__main__":
    fn = {
        "stdlib_xxhash": bench_stdlib_xxhash,
        "stdlib_lz4": bench_stdlib_lz4,
        "stdlib_chacha20": bench_stdlib_chacha20,
        "stdlib_radix_sort": bench_stdlib_radix_sort,
        "stdlib_aho_corasick": bench_stdlib_aho_corasick,
    }[sys.argv[1]]
    fn()
