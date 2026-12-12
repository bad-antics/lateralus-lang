"""benchmarks_combined.py - the five benchmark-ingest micro-benchmarks as a combined source.
Importable by run_benchmarks.py. Matching Python reference (Node in bench_ingest.js)."""

from .bench_ingest import xxhash64, lz4_roundtrip, chacha20_encrypt, aho_corasick, radix_sort_u32

def bench_xxhash64():
    data = bytes(range(256)) * 8192  # 2 MB
    return xxhash64(data)

def bench_lz4():
    data = bytes(range(256)) * 16384  # 4 MB
    return lz4_roundtrip(data)

def bench_chacha20():
    return chacha20_encrypt(1024 * 1024)  # 1 MB

def bench_aho_corasick():
    patterns = ["pat%d" % i for i in range(1000)]
    text = "x" * (1024 * 1024)  # 1 MB
    return aho_corasick(patterns, text)

def bench_radix_sort_u32():
    arr = [(i * 2654435761) & 0xFFFFFFFF for i in range(100000)]
    return sum(radix_sort_u32(arr)) % 1000000007

BENCHMARKS = {
    "xxhash64": bench_xxhash64,
    "lz4": bench_lz4,
    "chacha20": bench_chacha20,
    "aho_corasick": bench_aho_corasick,
    "radix_sort_u32": bench_radix_sort_u32,
}
