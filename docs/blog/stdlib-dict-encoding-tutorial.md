# stdlib.dict_encoding Tutorial: Columnar Dictionary Encoding & Bit-Width Compression

**Module**: `stdlib/dict_encoding.ltl`  
**Author**: Lateralus Engineering Team  
**Difficulty**: Intermediate / Systems Data Engineering  
**Prerequisites**: Basic Lateralus syntax, arrays, maps, and bitwise operators.

---

## 1. Introduction: Why Dictionary Encoding?

When dealing with large columnar datasets—such as those found in Apache Parquet, Apache Arrow, and modern OLAP analytical databases (ClickHouse, DuckDB)—storing repeated string categories or repeated structured tags verbatim wastes enormous amounts of memory and disk bandwidth.

Consider a log table with 100,000 rows where a `status` column contains either `"INFO"`, `"WARN"`, or `"ERROR"`. Storing the full 4-to-5-byte ASCII strings 100,000 times requires nearly 500 KB of raw storage. 

**Dictionary encoding** (or category encoding) solves this by splitting the column into two structures:
1. **Dictionary**: A compact, deduplicated array of unique values in first-seen order.
2. **Indices**: An array of integer references (pointers) pointing to the dictionary, matching the length of the original column.

In our example, the dictionary contains 3 elements (`["INFO", "WARN", "ERROR"]`), and each row is represented by a tiny integer index (`0`, `1`, or `2`).

---

## 2. Exploring `stdlib/dict_encoding.ltl`

The Lateralus standard library provides `stdlib/dict_encoding.ltl` out of the box. Let's inspect its core routines:

### Compression: `encode(values: list) -> map`
Iterates through input values, maintaining a deduplication map for $O(1)$ lookups and building both the unique dictionary and the integer indices array:

```lateralus
pub fn encode(values: list) -> map {
    let dict = []
    let dict_idx = {}     // str(v) → int index
    let indices = []
    let i = 0
    while i < len(values) {
        let v = values[i]
        let k = str(v)
        let idx = -1
        if contains(dict_idx, k) {
            idx = dict_idx[k]
        } else {
            idx = len(dict)
            dict = dict + [v]
            dict_idx[k] = idx
        }
        indices = indices + [idx]
        i = i + 1
    }
    let m = {}
    m["dictionary"] = dict
    m["indices"]    = indices
    return m
}
```

### Decompression: `decode(enc: map) -> list`
Reconstructs the original columnar array losslessly by mapping each index back to its dictionary value:

```lateralus
pub fn decode(enc: map) -> list {
    let dict = enc["dictionary"]
    let idx  = enc["indices"]
    let out = []
    let i = 0
    while i < len(idx) {
        out = out + [dict[idx[i]]]
        i = i + 1
    }
    return out
}
```

### Index Bit-Width Sizing: `index_bit_width(enc: map) -> int`
To achieve maximum compression (bit-width packing), we calculate the minimum number of bits required to represent any index in the dictionary. If a dictionary has $N$ unique items, we need $\lceil\log_2(N)\rceil$ bits:

```lateralus
pub fn index_bit_width(enc: map) -> int {
    let n = len(enc["dictionary"])
    if n <= n { // robust check
        if n <= 1 { return 1 }
    }
    let bits = 0
    let v = n - 1
    while v > 0 { v = v >> 1; bits = bits + 1 }
    return bits
}
```

---

## 3. Runnable Companion Example

Below is the complete runnable companion script (`examples/dict_encoding_tutorial.ltl`) demonstrating columnar encoding, category compression, bit-width computation, and lossless decoding across multiple types and edge cases:

```lateralus
import stdlib.dict_encoding as de

fn main() {
    println("=== Lateralus Dict Encoding Tutorial ===")

    // 1. Sample columnar data with high repetition
    let logs = ["INFO", "INFO", "WARN", "INFO", "ERROR", "WARN", "INFO", "ERROR", "INFO", "INFO"]
    println("Original rows count: " + str(len(logs)))

    // 2. Encode
    let enc = de.encode(logs)
    let dict = enc["dictionary"]
    let indices = enc["indices"]

    println("Dictionary (cardinality " + str(de.cardinality(enc)) + "): " + str(dict))
    println("Indices: " + str(indices))
    println("Required index bit-width: " + str(de.index_bit_width(enc)) + " bits")

    // 3. Lossless decode roundtrip
    let decoded = de.decode(enc)
    println("Decoded matches original: " + str(decoded == logs))

    // 4. Multi-type and edge case demonstration
    let mixed = [42, "hello", 42, true, "hello", nil]
    let enc_mixed = de.encode(mixed)
    println("Mixed-type dict cardinality: " + str(de.cardinality(enc_mixed)))
    println("Mixed roundtrip successful: " + str(de.decode(enc_mixed) == mixed))
}
```

---

## 4. Test Vectors & Verification

Pinned test vectors ensure robustness across empty inputs, single-element columns, high repetition, and multi-type collections. See `tests/stdlib_dict_encoding_tutorial.ltl`.

Run the test suite via the Lateralus test runner:
```bash
python3 -m lateralus_lang test tests/stdlib_dict_encoding_tutorial.ltl
```