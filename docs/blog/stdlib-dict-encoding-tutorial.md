# stdlib/dict_encoding — dictionary-encoded columns in Lateralus

`stdlib/dict_encoding.ltl` replaces a column of repeated values with two arrays —
a **dictionary** (deduplicated values, first-seen order) and an **indices** array —
the layout behind Parquet's `PLAIN_DICTIONARY`, Arrow's `DictionaryArray`, and every
OLAP engine that handles low-cardinality columns.

## API

| fn | returns |
|---|---|
| `encode(values: list) -> map` | `{dictionary: [...], indices: [...]}` |
| `decode(enc: map) -> list` | original values (lossless) |
| `cardinality(enc: map) -> int` | `len(dictionary)` |
| `index_bit_width(enc: map) -> int` | `ceil(log2(cardinality))` — bits per index |

## Walkthrough (pinned)

```text
vals    = [north, south, north, east, north, south, east, north]
enc     = encode(vals)
enc.dictionary = [north, south, east]          // first-seen order
enc.indices    = [0, 1, 0, 2, 0, 1, 2, 0]
cardinality    = 3
index_bit_width = 2                            // ceil(log2(3))
decode(enc) == vals → true                     // lossless round-trip

nums = encode([10, 20, 10, 30, 20, 10])
nums.dictionary = [10, 20, 30]
nums.indices    = [0, 1, 0, 2, 1, 0]
index_bit_width = 2

one = encode([solo, solo]) → cardinality 1, index_bit_width 1   // floor case
```

Bit width is the classic shift-count loop (`while v > 0 { v >>= 1; bits += 1 }`),
so a single-value dictionary still reports 1 bit — never 0.

## Files

- `examples/dict_encoding_tutorial.ltl` — runnable demo (self-contained mirror)
- `tests/stdlib_dict_encoding_tutorial.ltl` — pinned vectors, 3 test fns

## Verify

```sh
python -m lateralus_lang check examples/dict_encoding_tutorial.ltl   # ✓ OK
python -m lateralus_lang run   examples/dict_encoding_tutorial.ltl   # prints pinned block
python -m lateralus_lang check tests/stdlib_dict_encoding_tutorial.ltl
```

Pinned tests executed: **3/3 PASS** (transpiled via `py`, all booleans true).

## Notes (honest)

- Examples are **inline mirrors**: the runner's `import` resolves Python modules,
  not `.ltl` stdlib files, so demos carry their own copy of the module body —
  same pattern as the earlier tutorial batches.
- `str(v)` keys the index map, so `10` and `"10"` share a dictionary slot —
  intended for homogeneous columns.
