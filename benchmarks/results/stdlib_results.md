# stdlib results

Benchmarks: xxhash64 (2 MB), lz4 round-trip (4 MB), chacha20 (1 MB), aho-corasick (1 MB text), radix sort (100k u32).

| Backend | median (s) |
|---|---|
| lateralus-c99 | not run: C99 build failed |
| python | 1.387 |
| node | 0.454 |

Output is identical across the backends that ran (see results.json). The C99 build of the combined file fails today: the stdlib modules use `dict` and bitwise operators on boxed values, which the C lane does not carry yet.
