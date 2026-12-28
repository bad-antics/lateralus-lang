# Lateralus Stdlib Benchmark Results

Five stdlib micro-benchmarks (benchmark-ingest bounty): xxhash64 over 2 MiB, lz4 compress+decompress round-trip of 4 MiB, chacha20 encrypt 1 MiB, aho_corasick search of 1,000 patterns in 1 MiB, radix_sort_u32 on 100,000 keys. The Lateralus column runs stdlib/xxhash.ltl, lz4.ltl, chacha20.ltl, aho_corasick.ltl and radix_sort.ltl dropped into one combined source file (module-prefixed names); Python/Node are the matching references in benchmarks/reference/ on identical inputs. Outputs are checksums and must match across backends.

Note: in the combined source, `x = x + [v]` appends are normalized to `x += [v]` (in-place extend). The copying form is quadratic in the Python backend and cannot finish MiB-scale workloads; algorithm and outputs are unchanged.

Python 3.12.3 · Node v24.22.1 · gcc -O2 · 3 iters + 1 warmup

| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |
|-----------|-------------------|----------------------|------------|----------|--------|
| xxhash64 | — | 1.2795 | 0.2295 | 0.1792 | `12916653541022937651` |
| lz4 | — | 3.3345 | 0.9962 | 0.4962 | `16516:1:354793336` |
| chacha20 | — | 3.6390 | 2.3949 | 0.1519 | `133714595:3:84` |
| aho_corasick | — | 1.0905 | 0.2112 | 0.1209 | `38838:20215179:19986345504` |
| radix_sort | — | 0.7239 | 0.1356 | 0.1418 | `96242:2151054579:4294956382:164382804` |
