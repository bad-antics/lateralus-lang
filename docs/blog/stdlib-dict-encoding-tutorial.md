# Dictionary Encoding in Lateralus: stdlib/dict_encoding.ltl

## 1. Introduction

`stdlib/dict_encoding.ltl` implements **dictionary encoding** — the
columnar compression used by Parquet's `PLAIN_DICTIONARY`, Arrow's
`DictionaryArray`, and OLAP engines. A column of repeated values
becomes a deduplicated `dictionary` plus an `indices` array of the
same length pointing into it.

## 2. The `stdlib/dict_encoding.ltl` API

| Function | Returns |
|---|---|
| `encode(values)` | `{dictionary: [...], indices: [...]}` |
| `decode(enc)` | Original value list |
| `index_bit_width(enc)` | Bits needed per index (`ceil(log2(card))`, min 1) |
| `cardinality(enc)` | `len(dictionary)` |

## 3. Pinned Edge-Case Vectors

- **First-seen order**: the dictionary preserves order of first
  appearance — `encode(["z","a","z"])` → dict `["z","a"]`,
  indices `[0,1,0]` — it is **not** sorted.
- **Empty input**: `encode([])` → empty dict/indices;
  `cardinality` → `0`; `index_bit_width` → `1` (minimum).
- **Bit width** = bit-length of `cardinality - 1`:
  card 1→1, 2→1, 3→2, 4→2, 5→3.
- **Dedup key quirk**: uniqueness is keyed on `str(v)`, so values
  with identical string forms collide — `encode([1, "1"])` yields a
  **single** dictionary entry and indices `[0,0]`; `decode` then
  returns `[1, 1]` (first-seen value wins). Don't mix types whose
  `str()` forms coincide.

## 4. Runnable Example

`examples/dict_encoding_tutorial.ltl` encodes a low-cardinality
string column, prints dictionary/indices/cardinality/bit-width, and
verifies the decode roundtrip — run with
`lateralus run examples/dict_encoding_tutorial.ltl`.

## 5. Exercises

1. Add `encode_run_length` combining dict encoding with RLE indices.
2. Implement `estimate_savings(values)` comparing raw vs encoded size.
3. Write `encode_multi(columns)` sharing one dictionary across columns.
4. Add type-tagged dictionaries to avoid the `str()` collision.
