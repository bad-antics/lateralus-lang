# Lateralus Stdlib Benchmark Results

Python 3.13.17 · Node v26.14.0 · 1 iters + 0 warmup

| Benchmark | Lateralus interp (s) | Lateralus C99 (s) | Python (s) | Node (s) | Output |
|-----------|----------------------|-------------------|------------|----------|--------|
| fib | 0.9921 |  | 0.5426 | 0.1540 | `2178309` |
| sieve | 0.5222 |  | 0.0525 | 0.1125 | `5133` |
| mandelbrot | 0.6241 |  | 0.1723 | 0.1223 | `719122` |
| binary_trees | 0.5025 |  | 0.0534 | 0.1152 | `8191` |
| nbody | 0.5369 |  | 0.0849 | 0.1177 | `-14073.193837907826` |
| bench_xxhash64 |  |  | 0.9491 | 0.2789 | `5238468298423346461` |
| bench_lz4 |  |  |  | 0.3431 | `15949,false` |
| bench_chacha20 | 0.7683 |  | 4.6101 | 0.4806 | `chacha20(10000 bytes) decrypt_ok=True` |
| bench_aho_corasick |  |  | 0.4782 | 0.2584 | `0` |
| bench_radix_sort_u32 | 0.5770 |  | 0.2056 | 0.1332 | `radix_sort_u32(1000 keys) sorted_ok=True
first_key=4044148 last_key=2147139625` |
