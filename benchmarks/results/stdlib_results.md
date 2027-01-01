# Lateralus Stdlib Benchmark Results

Python 3.12.3 · Node v24.22.1 · gcc -O2 · 3 iters + 1 warmup

Inputs are generated deterministically (same generator in all three
implementations); every backend must print identical output.

| Benchmark | Lateralus C99 (s) | Lateralus interp (s) | Python (s) | Node (s) | Output |
|-----------|-------------------|----------------------|------------|----------|--------|
| stdlib_xxhash | — | 4.3141 | 2.3029 | 0.9253 | `10082588542690095401` |
| stdlib_lz4 | — | — | 1.6392 | 1.1254 | `4194304 / 14328847636320874277` |
| stdlib_chacha20 | — | — | 2.7883 | 0.2484 | `1966239303012132636` |
| stdlib_aho_corasick | — | 1.8358 | 0.3559 | 0.3431 | `1031024 / 2928` |
| stdlib_radix_sort | — | 1.3235 | 0.0789 | 0.1736 | `622515512 / 0 / 4294955749` |

Notes:
- The Lateralus interpreter backend (`lateralus_lang run`) enforces a
  60 s per-run cap. `stdlib_lz4` (4 MB) and `stdlib_chacha20` (1 MB)
  exceed it: both stdlib modules build output with per-element list
  concatenation (`out = out + [x]`), which is O(n^2) under the Python
  codegen. Their rows record the timeout; the Python and Node
  references complete and cross-check each other.
- The C99 backend does not yet compile the stdlib sources (the codegen
  emits prototypes using the untranslated `list` type), so the C99
  column records the build failure until the codegen learns the
  stdlib type annotations.
- `stdlib_aho_corasick`'s benchmark source shims `char_at()` (an
  interpreter builtin the Python codegen does not provide) so the
  module runs unchanged.
