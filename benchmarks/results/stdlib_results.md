# Lateralus Stdlib Benchmark Results

Python 3.12.10 · Node N/A · 3 iters + 1 warmup

| Benchmark | Workload | Python (s) | Node (s) | Expected Output |
|-----------|----------|------------|----------|-----------------|
| xxhash64 | xxhash64 over 2 MB of data | 0.5995 | N/A | 10633321533260155753 |
| lz4 | lz4 compress + decompress round-trip of 4 MB | 1.6492 | N/A | 4194304:9415628522155774105 |
| chacha20 | chacha20 encrypt 1 MB | 2.3147 | N/A | 9554736010660496456 |
| aho_corasick | aho_corasick search of 1,000 patterns in 1 MB | 0.1883 | N/A | 104857 |
| radix_sort_u32 | radix_sort_u32 on 100,000 keys | 0.1224 | N/A | 6431797198 |
