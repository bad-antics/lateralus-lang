# Lateralus stdlib Benchmark Results

Python 3.14.7 · Node v26.7.0 · gcc -O2 · 3 iters + 1 warmup

| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |
|-----------|-------------------|----------------------|------------|----------|--------|
| stdlib_xxhash | — | 2.2314 | 2.0407 | 0.2776 | `17855526821832976496` |
| stdlib_lz4 | — | 3.7298 | 2.5252 | 0.1334 | `96725` |
| stdlib_chacha20 | 0.0120 | 4.1099 | 3.8716 | 0.1601 | `133832279` |
| stdlib_aho_corasick | — | 1.5543 | 1.0621 | 0.1948 | `1000` |
| stdlib_radix_sort | — | 0.7479 | 0.1709 | 0.0697 | `14308384637489257472` |
