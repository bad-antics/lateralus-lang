#!/usr/bin/env python3
import sys
from collections import deque

def fnv1a_64(buf):
    h = 0xCBF29CE484222325
    for b in buf:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h

def xxh64(buf, seed=0):
    P1, P2, P3, P4, P5 = 11400714785074694791, 14029467366897019727, 1609587929392839161, 9650029242287828579, 2870177450012600261
    M = 0xFFFFFFFFFFFFFFFF
    rotl = lambda x, r: ((x << r) | (x >> (64 - r))) & M
    n, i = len(buf), 0
    if n >= 32:
        v1, v2, v3, v4 = (seed + P1 + P2) & M, (seed + P2) & M, seed & M, (seed - P1) & M
        while i <= n - 32:
            v1 = (rotl((v1 + int.from_bytes(buf[i:i+8], "little") * P2) & M, 31) * P1) & M
            v2 = (rotl((v2 + int.from_bytes(buf[i+8:i+16], "little") * P2) & M, 31) * P1) & M
            v3 = (rotl((v3 + int.from_bytes(buf[i+16:i+24], "little") * P2) & M, 31) * P1) & M
            v4 = (rotl((v4 + int.from_bytes(buf[i+24:i+32], "little") * P2) & M, 31) * P1) & M
            i += 32
        h = (rotl(v1, 1) + rotl(v2, 7) + rotl(v3, 12) + rotl(v4, 18)) & M
        for v in (v1, v2, v3, v4):
            h = (((h ^ ((rotl((v * P2) & M, 31) * P1) & M)) * P1) + P4) & M
    else:
        h = (seed + P5) & M
    h = (h + n) & M
    while i + 8 <= n:
        k1 = (rotl((int.from_bytes(buf[i:i+8], "little") * P2) & M, 31) * P1) & M
        h = ((rotl(h ^ k1, 27) * P1) + P4) & M
        i += 8
    while i + 4 <= n:
        h = ((rotl(h ^ ((int.from_bytes(buf[i:i+4], "little") * P1) & M), 23) * P2) + P3) & M
        i += 4
    while i < n:
        h = (rotl(h ^ ((buf[i] * P5) & M), 11) * P1) & M
        i += 1
    h ^= h >> 33; h = (h * P2) & M; h ^= h >> 29; h = (h * P3) & M; h ^= h >> 32
    return h

def bench_xxhash64():
    n = 2 * 1024 * 1024
    buf = bytearray(n)
    x = 0x12345678
    for i in range(n):
        x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
        buf[i] = (x >> 24) & 0xFF
    return str(xxh64(bytes(buf), 0))

def bench_lz4():
    n = 4 * 1024 * 1024
    pat = b"lateralus-telemetry-frame-0001::status=OK::latency_us=42\n"
    src = (pat * ((n // len(pat)) + 1))[:n]
    out = bytearray()
    ht = [-1] * 4096
    anchor, i, mf_limit = 0, 0, n - 12
    while i < mf_limit:
        v = int.from_bytes(src[i:i+4], "little")
        h = ((v * 2654435761) & 0xFFFFFFFF) >> 20
        ref = ht[h]
        ht[h] = i
        if ref >= 0 and (i - ref) <= 65535 and src[ref:ref+4] == src[i:i+4]:
            ml = 4
            while i + ml < n - 5 and src[ref + ml] == src[i + ml]:
                ml += 1
            ll = i - anchor
            out.append(((15 if ll >= 15 else ll) << 4) | (15 if (ml - 4) >= 15 else (ml - 4)))
            if ll >= 15:
                rem = ll - 15
                while rem >= 255: out.append(255); rem -= 255
                out.append(rem)
            out.extend(src[anchor:i])
            off = i - ref
            out.append(off & 0xFF); out.append((off >> 8) & 0xFF)
            if ml - 4 >= 15:
                rem = ml - 4 - 15
                while rem >= 255: out.append(255); rem -= 255
                out.append(rem)
            i += ml; anchor = i
        else:
            i += 1
    ll = n - anchor
    out.append((15 if ll >= 15 else ll) << 4)
    if ll >= 15:
        rem = ll - 15
        while rem >= 255: out.append(255); rem -= 255
        out.append(rem)
    out.extend(src[anchor:n])
    dec = bytearray()
    pos = 0
    while pos < len(out):
        tok = out[pos]; pos += 1
        l = tok >> 4
        if l == 15:
            while True:
                b = out[pos]; pos += 1; l += b
                if b != 255: break
        dec.extend(out[pos:pos+l]); pos += l
        if pos >= len(out): break
        off = out[pos] | (out[pos+1] << 8); pos += 2
        ml = (tok & 0x0F) + 4
        if (tok & 0x0F) == 15:
            while True:
                b = out[pos]; pos += 1; ml += b
                if b != 255: break
        start = len(dec) - off
        for k in range(ml):
            dec.append(dec[start + k])
    return f"{len(dec)}:{fnv1a_64(dec)}"

def bench_chacha20():
    n = 1024 * 1024
    key = [0x03020100 + i * 0x04040404 for i in range(8)]
    nonce = [0x00000000, 0x4a000000, 0x00000000]
    rotl = lambda v, c: ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF
    def qr(s, a, b, c, d):
        s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = rotl(s[d] ^ s[a], 16)
        s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = rotl(s[b] ^ s[c], 12)
        s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = rotl(s[d] ^ s[a], 8)
        s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = rotl(s[b] ^ s[c], 7)
    enc = bytearray(n)
    for blk in range(n // 64):
        init = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574] + key + [(1 + blk) & 0xFFFFFFFF] + nonce
        w = list(init)
        for _ in range(10):
            qr(w,0,4,8,12); qr(w,1,5,9,13); qr(w,2,6,10,14); qr(w,3,7,11,15)
            qr(w,0,5,10,15); qr(w,1,6,11,12); qr(w,2,7,8,13); qr(w,3,4,9,14)
        for i in range(16):
            word = (w[i] + init[i]) & 0xFFFFFFFF
            base = blk * 64 + i * 4
            enc[base] = ((base * 31 + 17) & 0xFF) ^ (word & 0xFF)
            enc[base+1] = (((base+1) * 31 + 17) & 0xFF) ^ ((word >> 8) & 0xFF)
            enc[base+2] = (((base+2) * 31 + 17) & 0xFF) ^ ((word >> 16) & 0xFF)
            enc[base+3] = (((base+3) * 31 + 17) & 0xFF) ^ ((word >> 24) & 0xFF)
    return str(fnv1a_64(enc))

def bench_aho_corasick():
    patterns = [f"pat{i:03d}" for i in range(1000)]
    goto, fail, out = [{}], [0], [[]]
    for pid, p in enumerate(patterns):
        node = 0
        for ch in p:
            c = ord(ch)
            if c not in goto[node]:
                goto[node][c] = len(goto)
                goto.append({}); fail.append(0); out.append([])
            node = goto[node][c]
        out[node].append(pid)
    q = deque(goto[0].values())
    while q:
        r = q.popleft()
        for c, u in goto[r].items():
            q.append(u)
            f = fail[r]
            while f > 0 and c not in goto[f]: f = fail[f]
            fail[u] = goto[f].get(c, 0)
            out[u] = out[u] + out[fail[u]]
    n = 1024 * 1024
    chunk = "".join(f"xxpat{i:03d}yy" for i in range(1000))
    text = (chunk * ((n // len(chunk)) + 1))[:n]
    node, matches = 0, 0
    for ch in text:
        c = ord(ch)
        while node > 0 and c not in goto[node]: node = fail[node]
        if c in goto[node]: node = goto[node][c]
        matches += len(out[node])
    return str(matches)

def bench_radix_sort_u32():
    n = 100000
    xs = [0] * n
    x = 0x9E3779B9
    for i in range(n):
        x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
        xs[i] = x
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for v in xs: buckets[(v >> shift) & 0xFF].append(v)
        xs = [v for b in buckets for v in b]
    return str(xs[0] + xs[50000] + xs[99999])

if __name__ == "__main__":
    fns = {"xxhash64": bench_xxhash64, "lz4": bench_lz4, "chacha20": bench_chacha20, "aho_corasick": bench_aho_corasick, "radix_sort_u32": bench_radix_sort_u32}
    print(fns[sys.argv[1]]())
