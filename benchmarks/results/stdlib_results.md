# Lateralus Stdlib Benchmark Results

Bounty sizes: xxhash 2 MiB, lz4 4 MiB round-trip, chacha20 1 MiB,
aho_corasick 1,000 patterns in 1 MiB, radix_sort_u32 100,000 keys.
Inputs deterministic (4096-byte LCG chunk repeated/truncated; 1000-key
LCG chunk repeated for radix), identical across Lateralus / Python /
Node. Each benchmark prints one line; harness verifies byte-identical
output before recording timings.

## Verified outputs (smoke scale, all three backends identical)

| Benchmark | Size | Output |
|-----------|------|--------|
| xxhash | 8192 | `xxhash 12427205380657650896` |
| lz4 | 16384 | `lz4 4173 2075892 1` |
| chacha20 | 4096 | `chacha20 521871 5eb02139eac0e35b` |
| aho_corasick | 16384 | `aho_corasick 451 123042 3699702` |
| radix_sort | 100000 | `radix_sort 14213050455118297400 63672 4289846810` |

radix_sort above is already full bounty size (100,000 keys) in all
three backends.

## Full bounty size: honest status

Python and Node references finish full size. The Lateralus
tree-walking interpreter does not finish lz4 (4 MiB) or chacha20
(1 MiB) today: hard 60 s per-run timeout in
`lateralus_lang/compiler.py`, and stdlib list building is
`out = out + [x]` per byte (quadratic). The C99 backend cannot take
over yet: it emits unknown type names for `list`/`dict` parameters
in stdlib modules. The harness therefore records timeouts as
timeouts (`--scale 1`) instead of inventing numbers, and
`--scale 256` produces the smoke table where all backends finish.

Run:
    python3 benchmarks/run_benchmarks.py --stdlib --scale 256
    python3 benchmarks/run_benchmarks.py --stdlib --scale 1
