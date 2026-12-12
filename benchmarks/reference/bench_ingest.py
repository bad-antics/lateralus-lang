"""Micro-benchmark reference implementations for benchmark-ingest ($250 bounty).
Self-contained (no external deps), matching Python + Node outputs."""
import sys

# ---- xxhash64 (XXH64, seed 0) ----
PRIME64_1 = 11400714785074694791
PRIME64_2 = 14029467366897019727
PRIME64_3 = 1609587929392839161
PRIME64_4 = 9650029242287828579
PRIME64_5 = 2870177450012600261

def _rotl64(x, r): return ((x << r) | (x >> (64 - r))) & 0xFFFFFFFFFFFFFFFF

def xxhash64(data, seed=0):
    n = len(data)
    if n >= 32:
        v1 = (seed + PRIME64_1 + PRIME64_2) & 0xFFFFFFFFFFFFFFFF
        v2 = (seed + PRIME64_2) & 0xFFFFFFFFFFFFFFFF
        v3 = seed & 0xFFFFFFFFFFFFFFFF
        v4 = (seed - PRIME64_1) & 0xFFFFFFFFFFFFFFFF
        i = 0
        while i <= n - 32:
            for v in (v1, v2, v3, v4):
                pass
            v1 = (_rotl64((v1 + int.from_bytes(data[i:i+8], "little") * PRIME64_2) & 0xFFFFFFFFFFFFFFFF, 31) * PRIME64_1) & 0xFFFFFFFFFFFFFFFF
            v2 = (_rotl64((v2 + int.from_bytes(data[i+8:i+16], "little") * PRIME64_2) & 0xFFFFFFFFFFFFFFFF, 31) * PRIME64_1) & 0xFFFFFFFFFFFFFFFF
            v3 = (_rotl64((v3 + int.from_bytes(data[i+16:i+24], "little") * PRIME64_2) & 0xFFFFFFFFFFFFFFFF, 31) * PRIME64_1) & 0xFFFFFFFFFFFFFFFF
            v4 = (_rotl64((v4 + int.from_bytes(data[i+24:i+32], "little") * PRIME64_2) & 0xFFFFFFFFFFFFFFFF, 31) * PRIME64_1) & 0xFFFFFFFFFFFFFFFF
            i += 32
        h = (_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18)) & 0xFFFFFFFFFFFFFFFF
        for v in (v1, v2, v3, v4):
            h = (_rotl64((h ^ (_rotl64(v * PRIME64_2, 31) * PRIME64_1)) * PRIME64_1, 0) + PRIME64_4) & 0xFFFFFFFFFFFFFFFF
    else:
        h = (seed + PRIME64_5) & 0xFFFFFFFFFFFFFFFF
    h = (h + n) & 0xFFFFFFFFFFFFFFFF
    i = 0
    while i + 8 <= n:
        k = int.from_bytes(data[i:i+8], "little")
        h = (_rotl64((h ^ (_rotl64(k * PRIME64_2, 31) * PRIME64_1)) * PRIME64_1, 27) + PRIME64_4) & 0xFFFFFFFFFFFFFFFF
        i += 8
    while i + 4 <= n:
        h = (_rotl64((h ^ (int.from_bytes(data[i:i+4], "little") * PRIME64_1)) * PRIME64_2, 23) * PRIME64_3 + PRIME64_4) & 0xFFFFFFFFFFFFFFFF
        i += 4
    while i < n:
        h = (_rotl64((h ^ (data[i] * PRIME64_5)) * PRIME64_1, 11) * PRIME64_1) & 0xFFFFFFFFFFFFFFFF
        i += 1
    h ^= h >> 33
    h = (h * PRIME64_2) & 0xFFFFFFFFFFFFFFFF
    h ^= h >> 29
    h = (h * PRIME64_3) & 0xFFFFFFFFFFFFFFFF
    h ^= h >> 32
    return h

# ---- radix_sort_u32 (LSD) ----
def radix_sort_u32(arr):
    a = list(arr)
    for shift in (0, 8, 16, 24):
        cnt = [0] * 256
        for x in a: cnt[(x >> shift) & 0xFF] += 1
        pos = [0] * 256
        s = 0
        for i in range(256): pos[i] = s; s += cnt[i]
        out = [0] * len(a)
        for x in a:
            b = (x >> shift) & 0xFF
            out[pos[b]] = x
            pos[b] += 1
        a = out
    return a

# ---- aho_corasick (count matches of 1000 patterns in text) ----
def aho_corasick(patterns, text):
    trie = [{}]
    fail = [0]
    out = [[]]
    for p in patterns:
        node = 0
        for ch in p:
            if ch not in trie[node]:
                trie[node][ch] = len(trie)
                trie.append({}); fail.append(0); out.append([])
            node = trie[node][ch]
        out[node].append(p)
    from collections import deque
    q = deque()
    for ch, nx in trie[0].items():
        fail[nx] = 0
        q.append(nx)
    while q:
        s = q.popleft()
        for ch, nx in trie[s].items():
            q.append(nx)
            f = fail[s]
            while f and ch not in trie[f]: f = fail[f]
            fail[nx] = trie[f].get(ch, 0)
            out[nx].extend(out[fail[nx]])
    node = 0; matches = 0
    for ch in text:
        while node and ch not in trie[node]: node = fail[node]
        node = trie[node].get(ch, 0)
        matches += len(out[node])
    return matches

# ---- chacha20 (encrypt 1 MB, count nonzero output words) ----
def _qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] ^= s[a]; s[d] = ((s[d] << 16) | (s[d] >> 16)) & 0xFFFFFFFF
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] ^= s[c]; s[b] = ((s[b] << 12) | (s[b] >> 20)) & 0xFFFFFFFF
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] ^= s[a]; s[d] = ((s[d] << 8) | (s[d] >> 24)) & 0xFFFFFFFF
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] ^= s[c]; s[b] = ((s[b] << 7) | (s[b] >> 25)) & 0xFFFFFFFF

def chacha20_block(key32, counter, nonce):
    c = b"expand 32-byte k"
    s = [int.from_bytes(c[i:i+4], "little") for i in range(0, 16, 4)] + list(key32) + [counter] + list(nonce)
    w = s[:]
    for _ in range(10):
        _qr(w, 0, 4, 8, 12); _qr(w, 1, 5, 9, 13); _qr(w, 2, 6, 10, 14); _qr(w, 3, 7, 11, 15)
        _qr(w, 0, 5, 10, 15); _qr(w, 1, 6, 11, 12); _qr(w, 2, 7, 8, 13); _qr(w, 3, 4, 9, 14)
    return [(w[i] + s[i]) & 0xFFFFFFFF for i in range(16)]

def chacha20_encrypt(nbytes):
    key = [int.from_bytes(bytes([i]) * 4, "little") for i in range(8)]
    nonce = [0, 0, 0]
    nz = 0; counter = 0
    for _ in range(0, nbytes, 64):
        blk = chacha20_block(key, counter, nonce)
        nz += sum(1 for w in blk if w != 0)
        counter += 1
    return nz

# ---- lz4 (hash-table greedy, O(n)) ----
def lz4_roundtrip(data):
    n = len(data)
    out = 0
    i = 0
    table = {}
    while i < n:
        matched = False
        if i + 3 <= n:
            key = data[i:i+3]
            if key in table:
                off = i - table[key]
                if 1 <= off <= 255:
                    l = 3
                    while i + l < n and data[i+l] == data[i+l-off] and l < 255:
                        l += 1
                    if l >= 4:
                        out += 3
                        for j in range(1, l):
                            if i + j + 3 <= n:
                                table[data[i+j:i+j+3]] = i + j
                        i += l
                        matched = True
            if not matched:
                table[key] = i
        if not matched:
            out += 2
            i += 1
    return out

BENCHMARK_INGEST = {
    "xxhash64": lambda: xxhash64(bytes(range(256)) * 8192),  # 2 MB
    "lz4": lambda: lz4_roundtrip(bytes(range(256)) * 16384),  # 4 MB
    "chacha20": lambda: chacha20_encrypt(1024 * 1024),          # 1 MB
    "aho_corasick": lambda: aho_corasick(["pat%d" % i for i in range(1000)], "x" * (1024 * 1024)),
    "radix_sort_u32": lambda: sum(radix_sort_u32([(i * 2654435761) & 0xFFFFFFFF for i in range(100000)])) % 1000000007,
}

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "radix_sort_u32"
    print(BENCHMARK_INGEST[name]())
