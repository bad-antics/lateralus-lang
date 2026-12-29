# Lateralus Stdlib Ingest Benchmark Results

Python 3.13.12 · Node v22.23.4 · Lateralus interpreter (`lateralus run`, combined stdlib source) · 5 iters + 2 warmup

| Benchmark | Workload | Lateralus (s) | Python (s) | Node (s) | Output |
|-----------|----------|---------------|------------|----------|--------|
| xxhash64 | xxHash64 over 2 MiB | 0.8899 | 0.2083 | 0.1267 | `7072110194965146758` |
| lz4 | LZ4 compress + decompress round-trip, 4 MiB | 1.9740 | 0.9642 | 0.2451 | `clen=16714 dlen=4194304 fnv_c=11401676311064559078 fnv_d=13343964697957901093` |
| chacha20 | ChaCha20 encrypt, 1 MiB | 2.7979 | 2.0837 | 0.1272 | `len=1048576 fnv=8077761669609859617` |
| aho_corasick | 1,000 patterns searched in 1 MiB text | 1.3892 | 0.1341 | 0.0763 | `hits=16384 hash=422557626` |
| radix_sort_u32 | LSD radix sort, 100,000 u32 keys | 0.7865 | 0.1551 | 0.0862 | `n=100000 fnv=3566148306655272382 min=31950 max=4294949485` |

## Notes

- `lateralus` runs `benchmarks/build/stdlib_suite.ltl`, which the harness generates by concatenating the namespaced `stdlib/{xxhash,lz4,chacha20,aho_corasick,radix_sort}.ltl` modules with the driver in `benchmarks/src/stdlib_suite.ltl`.
- All three backends build the same deterministic inputs and must print the same output; the harness reports `OK` for a benchmark only when every backend agrees.
- The C99 backend is not used for this suite: these stdlib modules are list/dict/str based and outside the typed C codegen's supported subset.
- Wall time is `time.perf_counter()` around the whole process (includes interpreter startup); the table shows the median of the measured runs.
