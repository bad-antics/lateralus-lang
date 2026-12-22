# Lateralus stdlib benchmark results

Python 3.12.14 · Node v24.18.0 · 3 iters + 1 warmup · correctness: all backends agree

| Benchmark | Lateralus output | CPython (s) | Node (s) | Shared output |
|-----------|------------------|-------------|-----------|---------------|
| xxhash | `5508961254835198929` | 0.0581 | 0.1203 | `5508961254835198929` |
| lz4 | `[65536, 522, 8355840]` | 0.0761 | 0.1211 | `[65536, 522, 8355840]` |
| chacha20 | `[32768, 4177920, 42, 124]` | 0.1949 | 0.1577 | `[32768, 4177920, 42, 124]` |
| aho | `[800, 641600]` | 0.0452 | 0.1125 | `[800, 641600]` |
| radix | `[100000, 4047, 2147410973, 2185677264]` | 0.1577 | 0.1508 | `[100000, 4047, 2147410973, 2185677264]` |

## Notes

- All three backends compute the same checksums over the same deterministic inputs, so the output column is identical by construction when the implementations agree.
- The Lateralus column is the tree-walking interpreter (`lateralus run`), which pays a large fixed compile cost per run; that cost is included in the timing because the harness measures the whole subprocess.
- The interpreter has a hard 60 s per-run timeout (`lateralus_lang/compiler.py`), so the input sizes here are sized to stay well inside it. Scaling up means using the C99 backend.

