#!/usr/bin/env python3
"""Extended benchmarks for xxhash, lz4, chacha20, aho_corasick, radix_sort."""
import time
import random
import string
import xxhash
import lz4.frame
from Crypto.Cipher import ChaCha20
import os


def benchmark_xxhash64(data_size_mb=2):
    """Benchmark xxhash64 over 2 MB of data."""
    data = os.urandom(data_size_mb * 1024 * 1024)
    t0 = time.perf_counter()
    hash_val = xxhash.xxh64(data).intdigest()
    elapsed = time.perf_counter() - t0
    return elapsed, hash_val


def benchmark_lz4_roundtrip(data_size_mb=4):
    """Benchmark lz4 compress + decompress round-trip of 4 MB."""
    data = os.urandom(data_size_mb * 1024 * 1024)
    t0 = time.perf_counter()
    compressed = lz4.frame.compress(data)
    decompressed = lz4.frame.decompress(compressed)
    elapsed = time.perf_counter() - t0
    assert data == decompressed, "LZ4 round-trip failed"
    return elapsed, len(compressed)


def benchmark_chacha20_encrypt(data_size_mb=1):
    """Benchmark chacha20 encrypt 1 MB."""
    data = os.urandom(data_size_mb * 1024 * 1024)
    key = os.urandom(32)
    nonce = os.urandom(12)
    cipher = ChaCha20.new(key=key, nonce=nonce)
    t0 = time.perf_counter()
    encrypted = cipher.encrypt(data)
    elapsed = time.perf_counter() - t0
    return elapsed, len(encrypted)


def benchmark_aho_corasick_search(patterns_count=1000, text_size_mb=1):
    """Benchmark aho_corasick search of 1,000 patterns in 1 MB of text."""
    # Generate random patterns
    patterns = [''.join(random.choices(string.ascii_lowercase, k=random.randint(3, 10))) 
                for _ in range(patterns_count)]
    
    # Generate random text
    text = ''.join(random.choices(string.ascii_lowercase, k=text_size_mb * 1024 * 1024))
    
    # Build automaton
    import ahocorasick
    A = ahocorasick.Automaton()
    for idx, pattern in enumerate(patterns):
        A.add_word(pattern, (idx, pattern))
    A.make_automaton()
    
    # Search
    t0 = time.perf_counter()
    matches = list(A.iter(text))
    elapsed = time.perf_counter() - t0
    return elapsed, len(matches)


def benchmark_radix_sort_u32(keys_count=100000):
    """Benchmark radix_sort_u32 on 100,000 keys."""
    keys = [random.randint(0, 2**32 - 1) for _ in range(keys_count)]
    
    def radix_sort_u32(arr):
        """Radix sort for 32-bit unsigned integers."""
        if not arr:
            return arr
        
        # Find max to determine number of passes
        max_val = max(arr)
        exp = 1
        n = len(arr)
        result = arr[:]
        
        while max_val // exp > 0:
            # Count occurrences
            count = [0] * 10
            for i in range(n):
                count[(result[i] // exp) % 10] += 1
            
            # Change count[i] so that count[i] now contains actual
            # position of this digit in output[]
            for i in range(1, 10):
                count[i] += count[i - 1]
            
            # Build output array
            output = [0] * n
            for i in range(n - 1, -1, -1):
                output[count[(result[i] // exp) % 10] - 1] = result[i]
                count[(result[i] // exp) % 10] -= 1
            
            result = output
            exp *= 10
        
        return result
    
    t0 = time.perf_counter()
    sorted_keys = radix_sort_u32(keys)
    elapsed = time.perf_counter() - t0
    assert sorted_keys == sorted(keys), "Radix sort failed"
    return elapsed, len(sorted_keys)


if __name__ == "__main__":
    print("Running extended benchmarks...")
    print()
    
    print("1. xxhash64 over 2 MB:")
    elapsed, hash_val = benchmark_xxhash64()
    print(f"   Time: {elapsed:.4f}s, Hash: {hash_val}")
    print()
    
    print("2. lz4 compress + decompress (4 MB):")
    elapsed, comp_size = benchmark_lz4_roundtrip()
    print(f"   Time: {elapsed:.4f}s, Compressed size: {comp_size} bytes")
    print()
    
    print("3. chacha20 encrypt (1 MB):")
    elapsed, enc_size = benchmark_chacha20_encrypt()
    print(f"   Time: {elapsed:.4f}s, Encrypted size: {enc_size} bytes")
    print()
    
    print("4. aho_corasick search (1000 patterns in 1 MB):")
    try:
        elapsed, matches = benchmark_aho_corasick_search()
        print(f"   Time: {elapsed:.4f}s, Matches: {matches}")
    except ImportError:
        print("   SKIP: ahocorasick not available")
    print()
    
    print("5. radix_sort_u32 (100,000 keys):")
    elapsed, count = benchmark_radix_sort_u32()
    print(f"   Time: {elapsed:.4f}s, Keys sorted: {count}")
