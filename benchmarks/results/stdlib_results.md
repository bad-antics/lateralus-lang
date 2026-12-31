# Lateralus Benchmark Results

Python 3.12.3 · Node v20.20.2 · gcc -O2 · 3 iters + 1 warmup

| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |
|-----------|-------------------|----------------------|------------|----------|--------|
| fib | — | — | 0.4787 | 0.0787 | `2178309` |
| sieve | — | — | 0.1086 | 0.0400 | `5133` |
| mandelbrot | — | — | 0.1954 | 0.0449 | `719122` |
| binary_trees | — | — | 0.0916 | 0.0431 | `8191` |
| nbody | — | — | 0.1120 | 0.0398 | `-14073.193837907827` |
| fnv1a_64 | — | — | 0.3737 | 0.1334 | `7ab6a128b6a22325` |
| lz4_roundtrip | — | — | 0.0922 | 0.0347 | `4194304` |
| chacha20_encrypt | — | — | 0.0921 | 0.0399 | `76b8e0ada0f13d90405d6ae55386bd28` |
| aho_corasick | — | — | 0.2869 | 0.2112 | `1048575000` |
| radix_sort_u32 | — | — | 0.1765 | 0.1121 | `4294955749` |
