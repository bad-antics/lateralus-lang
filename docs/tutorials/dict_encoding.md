# Dictionary Encoding Tutorial in Lateralus

Dictionary encoding is a foundational compression and columnar layout technique used in Apache Parquet (`PLAIN_DICTIONARY`), Apache Arrow (`DictionaryArray`), and high-performance OLAP query engines.

## Concepts Covered

1. **First-seen Dictionary Order**: Preserving discovery sequence as unique values are encountered.
2. **Columnar Round-trips**: Compressing repetitive string or mixed-type columns into integer indices and compact value dictionaries.
3. **Cardinality & Bit Width**: Calculating unique value counts and index bit widths (`index_bit_width`) for optimal memory footprint estimation.
4. **Filtering & Decoding**: Querying and operating directly on encoded representations before materialization.

## Runnable Example

See `examples/dict_encoding_demo.ltl` and run it via:
```bash
python3 examples/dict_encoding_runner.py
```

## Standard Library Reference

`stdlib/dict_encoding.ltl` provides:
- `encode(values: list) -> map`
- `decode(enc: map) -> list`
- `index_bit_width(enc: map) -> int`
- `cardinality(enc: map) -> int`