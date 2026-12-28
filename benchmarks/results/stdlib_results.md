# Lateralus Stdlib Benchmark Results

Python 3.12.16 · Node v22.22.0 · Apple clang version 21.0.0 (clang-2100.4.1.1) · 1 iters + 1 warmup

Inputs: xorshift64 PRNG (Marsaglia, 64-bit state, masked); byte p = low 8 bits of step p+1; per-bench seeds in benchmarks/src/*.ltl headers; digests = FNV-1a 64 (basis 0xCBF29CE484222325, prime 0x100000001B3)

| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |
|-----------|-------------------|----------------------|------------|----------|--------|
| xxhash64_2mb | 0.0060 | 0.7387 | 0.3595 | 0.1582 | `xxhash64=0xc38c15d5b6d8e228 over 2097152 bytes` |
| chacha20_1mb | 0.0069 | 1.5590 | 1.0345 | 0.0992 | `chacha20 len=1048576 ct8=b4089cedfb885497 digest=0x34ff6b859b62c240` |
| radix_sort_u32_100k | 0.0052 | 2.1499 | 0.0862 | 0.0392 | `radix ok=1 n=100000 first=46470 last=4294923992 digest=0x0638627fc20800e5` |

## Per-backend min / median (s)

| Benchmark | Backend | min | median |
|-----------|---------|-----|--------|
| xxhash64_2mb | lateralus-c99 | 0.0060 | 0.0060 |
| xxhash64_2mb | lateralus | 0.7387 | 0.7387 |
| xxhash64_2mb | python | 0.3595 | 0.3595 |
| xxhash64_2mb | node | 0.1582 | 0.1582 |
| chacha20_1mb | lateralus-c99 | 0.0069 | 0.0069 |
| chacha20_1mb | lateralus | 1.5590 | 1.5590 |
| chacha20_1mb | python | 1.0345 | 1.0345 |
| chacha20_1mb | node | 0.0992 | 0.0992 |
| radix_sort_u32_100k | lateralus-c99 | 0.0052 | 0.0052 |
| radix_sort_u32_100k | lateralus | 2.1499 | 2.1499 |
| radix_sort_u32_100k | python | 0.0862 | 0.0862 |
| radix_sort_u32_100k | node | 0.0392 | 0.0392 |

## Correctness (all backends' stdout byte-identical)

- xxhash64_2mb: OK (lateralus, lateralus-c99, node, python)
- chacha20_1mb: OK (lateralus, lateralus-c99, node, python)
- radix_sort_u32_100k: OK (lateralus, lateralus-c99, node, python)
