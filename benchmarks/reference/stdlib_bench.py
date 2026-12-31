"""Python reference implementations for the stdlib micro-benchmarks.

Mirrors benchmarks/src/stdlib_suite.ltl exactly: same deterministic
inputs (4096-byte LCG chunk repeated/truncated; 1000-key LCG chunk
repeated for radix), same algorithms, same one-line outputs.

Usage: python3 stdlib_bench.py <bench> [size]
  bench: xxhash | lz4 | chacha20 | aho_corasick | radix_sort
  size:  input size override (default = bounty size)
"""
import sys

MASK64 = (1 << 64) - 1
CHUNK = 4096

BOUNTY_SIZES = {
    "xxhash": 2 * 1024 * 1024,
    "lz4": 4 * 1024 * 1024,
    "chacha20": 1 * 1024 * 1024,
    "aho_corasick": 1 * 1024 * 1024,
    "radix_sort": 100000,
}


def chunk_bytes(seed, n=CHUNK):
    state = seed & 0x7FFFFFFF
    out = bytearray()
    for _ in range(n):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        out.append((state >> 16) & 0xFF)
    return bytes(out)


def make_bytes(n, seed):
    chunk = chunk_bytes(seed)
    reps = (n + len(chunk) - 1) // len(chunk)
    return (chunk * reps)[:n]


def make_text(n):
    chunk = ("the quick brown fox pat0042 jumps over the lazy dog "
             "pat0777 while lateralus hashes codecs and crypto pat0001 ")
    reps = (n + len(chunk) - 1) // len(chunk)
    return (chunk * reps)[:n]


def make_keys(n):
    state = 22222
    chunk = []
    for _ in range(1000):
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        chunk.append(state)
    reps = (n + len(chunk) - 1) // len(chunk)
    return (chunk * reps)[:n]


# -- xxHash64 (canonical spec, seed 0) --------------------------------------
P1, P2, P3, P4, P5 = (0x9E3779B185EBCA87, 0xC2B2AE3D27D4EB4F,
                      0x165667B19E3779F9, 0x85EBCA77C2B2AE63,
                      0x27D4EB2F165667C5)


def _rotl(v, r):
    return ((v << r) | (v >> (64 - r))) & MASK64


def _round(acc, inp):
    acc = (acc + inp * P2) & MASK64
    acc = _rotl(acc, 31)
    return (acc * P1) & MASK64


def _merge(acc, val):
    acc ^= _round(0, val)
    return (acc * P1 + P4) & MASK64


def xxhash64(buf, seed=0):
    n = len(buf)
    i = 0
    if n >= 32:
        v1 = (seed + P1 + P2) & MASK64
        v2 = (seed + P2) & MASK64
        v3 = seed & MASK64
        v4 = (seed - P1) & MASK64
        while i + 32 <= n:
            v1 = _round(v1, int.from_bytes(buf[i:i + 8], "little"))
            v2 = _round(v2, int.from_bytes(buf[i + 8:i + 16], "little"))
            v3 = _round(v3, int.from_bytes(buf[i + 16:i + 24], "little"))
            v4 = _round(v4, int.from_bytes(buf[i + 24:i + 32], "little"))
            i += 32
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & MASK64
        h = _merge(h, v1); h = _merge(h, v2); h = _merge(h, v3); h = _merge(h, v4)
    else:
        h = (seed + P5) & MASK64
    h = (h + n) & MASK64
    while i + 8 <= n:
        h ^= _round(0, int.from_bytes(buf[i:i + 8], "little"))
        h = (_rotl(h, 27) * P1 + P4) & MASK64
        i += 8
    if i + 4 <= n:
        h ^= (int.from_bytes(buf[i:i + 4], "little") * P1) & MASK64
        h = (_rotl(h, 23) * P2 + P3) & MASK64
        i += 4
    while i < n:
        h ^= (buf[i] * P5) & MASK64
        h = (_rotl(h, 11) * P1) & MASK64
        i += 1
    h ^= h >> 33; h = (h * P2) & MASK64
    h ^= h >> 29; h = (h * P3) & MASK64
    h ^= h >> 32
    return h


# -- LZ4 block codec (mirrors stdlib/lz4.ltl greedy matcher) -----------------
def _lz4_hash4(buf, i):
    v = int.from_bytes(buf[i:i + 4], "little")
    return ((v * 2654435761) & 0xFFFFFFFF) >> 20 & 4095


def lz4_compress(src):
    n = len(src)
    out = bytearray()

    def emit_var(v):
        while v >= 255:
            out.append(255); v -= 255
        out.append(v)

    if n < 17:
        if n >= 15:
            out.append(0xF0); emit_var(n - 15)
        else:
            out.append((n << 4) & 0xFF)
        out += src
        return bytes(out)
    htab = [-1] * 4096
    anchor = 0
    i = 0
    end_limit = n - 17
    while i <= end_limit:
        hv = _lz4_hash4(src, i)
        ref = htab[hv]
        htab[hv] = i
        if (ref >= 0 and i - ref <= 65535
                and src[ref:ref + 4] == src[i:i + 4]):
            mlen = 4
            while i + mlen < n - 5 and src[ref + mlen] == src[i + mlen]:
                mlen += 1
            lit_len = i - anchor
            mlen_t = mlen - 4
            out.append(((min(lit_len, 15) << 4) | min(mlen_t, 15)) & 0xFF)
            if lit_len >= 15:
                emit_var(lit_len - 15)
            out += src[anchor:anchor + lit_len]
            off = i - ref
            out += bytes([off & 0xFF, (off >> 8) & 0xFF])
            if mlen_t >= 15:
                emit_var(mlen_t - 15)
            i += mlen
            anchor = i
        else:
            i += 1
    lit_len = n - anchor
    if lit_len >= 15:
        out.append(0xF0); emit_var(lit_len - 15)
    else:
        out.append((lit_len << 4) & 0xFF)
    out += src[anchor:]
    return bytes(out)


def lz4_decompress(src):
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        tok = src[i]; i += 1
        lit_len = tok >> 4
        if lit_len == 15:
            while True:
                b = src[i]; i += 1; lit_len += b
                if b != 255:
                    break
        out += src[i:i + lit_len]
        i += lit_len
        if i >= n:
            return bytes(out)
        off = src[i] | (src[i + 1] << 8); i += 2
        mlen = tok & 0x0F
        if mlen == 15:
            while True:
                b = src[i]; i += 1; mlen += b
                if b != 255:
                    break
        mlen += 4
        start = len(out) - off
        for m in range(mlen):
            out.append(out[start + m])
    return bytes(out)


# -- ChaCha20 (RFC 8439) ------------------------------------------------------
def _rotl32(v, r):
    return ((v << r) | (v >> (32 - r))) & 0xFFFFFFFF


def _quarter(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF; s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF; s[b] = _rotl32(s[b] ^ s[c], 7)


def chacha20_xor(key, nonce, counter, data):
    out = bytearray()
    i = 0
    while i < len(data):
        s = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
        s += [int.from_bytes(key[j:j + 4], "little") for j in range(0, 32, 4)]
        s.append(counter & 0xFFFFFFFF)
        s += [int.from_bytes(nonce[j:j + 4], "little") for j in range(0, 12, 4)]
        w = list(s)
        for _ in range(10):
            _quarter(w, 0, 4, 8, 12); _quarter(w, 1, 5, 9, 13)
            _quarter(w, 2, 6, 10, 14); _quarter(w, 3, 7, 11, 15)
            _quarter(w, 0, 5, 10, 15); _quarter(w, 1, 6, 11, 12)
            _quarter(w, 2, 7, 8, 13); _quarter(w, 3, 4, 9, 14)
        ks = b"".join(((w[k] + s[k]) & 0xFFFFFFFF).to_bytes(4, "little")
                      for k in range(16))
        take = min(64, len(data) - i)
        out += bytes(data[i + j] ^ ks[j] for j in range(take))
        i += 64
        counter += 1
    return bytes(out)


# -- Aho-Corasick -------------------------------------------------------------
def aho_find_all(patterns, text):
    goto = [{}]
    fail = [0]
    output = [[]]
    for pid, p in enumerate(patterns):
        node = 0
        for ch in p:
            nxt = goto[node].get(ch)
            if nxt is None:
                nxt = len(goto)
                goto[node][ch] = nxt
                goto.append({}); fail.append(0); output.append([])
            node = nxt
        output[node].append(pid)
    from collections import deque
    q = deque()
    for ch, child in goto[0].items():
        fail[child] = 0
        q.append(child)
    while q:
        u = q.popleft()
        for ch, v in goto[u].items():
            q.append(v)
            f = fail[u]
            while f > 0 and ch not in goto[f]:
                f = fail[f]
            fallback = goto[f].get(ch, 0)
            if fallback == v:
                fallback = 0
            fail[v] = fallback
            output[v] = output[v] + output[fallback]
    hits = []
    node = 0
    for i, ch in enumerate(text):
        while node > 0 and ch not in goto[node]:
            node = fail[node]
        node = goto[node].get(ch, 0)
        for pid in output[node]:
            hits.append((pid, i + 1))
    return hits


# -- Radix sort u32 (LSD byte passes, mirrors stdlib/radix_sort.ltl) ----------
def radix_sort_u32(xs):
    for shift in (0, 8, 16, 24):
        buckets = [[] for _ in range(256)]
        for v in xs:
            buckets[(v >> shift) & 0xFF].append(v)
        xs = [v for b in buckets for v in b]
    return xs


def run(bench, size):
    if bench == "xxhash":
        data = make_bytes(size, 11111)
        return f"xxhash {xxhash64(data, 0)}"
    if bench == "lz4":
        data = make_bytes(size, 33333)
        comp = lz4_compress(data)
        decomp = lz4_decompress(comp)
        ok = 1 if decomp == data else 0
        return f"lz4 {len(comp)} {sum(decomp) & MASK64} {ok}"
    if bench == "chacha20":
        data = make_bytes(size, 44444)
        key = bytes(range(32))
        nonce = bytes(range(12))
        enc = chacha20_xor(key, nonce, 1, data)
        return f"chacha20 {sum(enc) & MASK64} {enc[:8].hex()}"
    if bench == "aho_corasick":
        patterns = [f"pat{i:04d}" for i in range(1000)]
        text = make_text(size)
        hits = aho_find_all(patterns, text)
        return (f"aho_corasick {len(hits)} "
                f"{sum(p for p, _ in hits)} {sum(e for _, e in hits)}")
    if bench == "radix_sort":
        keys = make_keys(size)
        srt = radix_sort_u32(keys)
        checksum = sum((i + 1) * v for i, v in enumerate(srt)) & MASK64
        return f"radix_sort {checksum} {srt[0]} {srt[-1]}"
    raise SystemExit(f"unknown bench {bench}")


if __name__ == "__main__":
    bench = sys.argv[1]
    size = int(sys.argv[2]) if len(sys.argv) > 2 else BOUNTY_SIZES[bench]
    print(run(bench, size))
