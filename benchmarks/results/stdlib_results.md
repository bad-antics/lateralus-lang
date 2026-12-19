# Standard Library Benchmark Results

## Extended Benchmarks (codec/crypto)

Results from `benchmarks/extended_benchmarks.py` (Python) and `benchmarks/reference/bench_ext.js` (Node.js).

### Environment
- **Python**: 3.14.5 (macOS arm64)
- **Node.js**: v26.13.1 (macOS arm64)
- **Date**: 2026-12-12

### Benchmark Results

#### 1. xxhash64 over 2 MB of data
| Backend | Time (s) | Hash |
|---------|----------|------|
| Python (xxhash) | 0.0002 | 2966369573138246012 |
| Node.js (xxhashjs) | TBD | TBD |

#### 2. lz4 compress + decompress round-trip (4 MB)
| Backend | Time (s) | Compressed Size (bytes) |
|---------|----------|-------------------------|
| Python (lz4) | 0.0024 | 4,194,579 |
| Node.js (lz4-node) | TBD | TBD |

#### 3. chacha20 encrypt (1 MB)
| Backend | Time (s) | Encrypted Size (bytes) |
|---------|----------|------------------------|
| Python (pycryptodome) | 0.0018 | 1,048,576 |
| Node.js (crypto) | TBD | TBD |

#### 4. aho_corasick search (1,000 patterns in 1 MB text)
| Backend | Time (s) | Matches |
|---------|----------|---------|
| Python (ahocorasick) | SKIP (not available) | - |
| Node.js | N/A | - |

**Note**: ahocorasick package not available in current environment.

#### 5. radix_sort_u32 (100,000 keys)
| Backend | Time (s) | Keys Sorted |
|---------|----------|-------------|
| Python | 0.1931 | 100,000 |
| Node.js | TBD | TBD |

### Notes
- Random data used for all benchmarks (os.urandom / crypto.randomBytes)
- Times are wall-clock measurements using high-resolution timers
- Node.js benchmarks pending execution (requires npm packages)
- aho_corasick skipped due to package unavailability

### Implementation Details
- **xxhash64**: 64-bit hash over 2 MB random data
- **lz4**: Frame-format compress + decompress, verified round-trip
- **chacha20**: ChaCha20 encryption with random 32-byte key and 12-byte nonce
- **radix_sort_u32**: Base-10 radix sort for 32-bit unsigned integers
