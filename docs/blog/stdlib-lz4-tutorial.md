# stdlib/lz4 — LZ4 block codec (pure Lateralus)

`stdlib/lz4.ltl` implements the **LZ4 block format** (no frame header): token
byte → literal-length extension → literals → 2-byte little-endian match offset →
match-length extension. The compressor is a 16-bit hash-chain greedy matcher
(lz4-style "fast" mode); the decompressor is canonical and handles overlapping
copies (RLE-style matches).

Spec: <https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md>

## API

| fn | purpose |
|---|---|
| `compress(src: list[int]) -> list[int]` | bytes → LZ4 block |
| `decompress(src: list[int]) -> list[int]` | block → original bytes |

Inputs are byte lists (`ord()` over a string), outputs are byte lists — the
demo converts with a local `bytes_of`.

## Walkthrough (pinned)

```text
small = "hello lz4" (9 bytes)
compress(small) = [144, 104, 101, 108, 108, 111, 32, 108, 122, 52]
  // token 144 = 0x90 → 9 literal bytes, no match (below MF limits)
decompress(cs) == small → true

rep = "abc" × 16 (48 bytes)
compress(rep) → 13 bytes          // real matches: 48 → 13 (3.7×)
decompress(cr) == rep → true

sentence (89 bytes, two copies of "the quick brown fox …")
compress → 57 bytes               // 89 → 57
decompress(ct) == sent → true     // lossless
```

## Files

- `examples/lz4_tutorial.ltl` — runnable demo
- `tests/stdlib_lz4_tutorial.ltl` — pinned vectors, 3 test fns (exact bytes + sizes + round-trips)

## Verify

```sh
python -m lateralus_lang check examples/lz4_tutorial.ltl   # ✓ OK
python -m lateralus_lang run   examples/lz4_tutorial.ltl   # prints pinned block
python -m lateralus_lang check tests/stdlib_lz4_tutorial.ltl
```

Pinned tests executed: **3/3 PASS**.

## Notes (honest)

- Greedy hash-chain, not optimal parsing — expect solid ratios on repetitive
  data (3.7× here), modest ones on natural text (1.6×). No entropy stage;
  that's LZ4, not gzip.
- The compressor is deterministic (fixed hash table, fixed limits), so exact
  compressed bytes are safely pinned for small inputs.
- Frame format (magic, block checksums) is out of scope — the stdlib header
  says so; pair with a frame writer if you need `.lz4` files.
