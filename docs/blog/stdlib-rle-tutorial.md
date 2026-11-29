# Run-Length Encoding (RLE) Tutorial

## Algorithmic Principles

Run-Length Encoding (RLE) is a lossless data compression algorithm that replaces consecutive repeated values with a count and a single instance of the value. For example, the sequence `AAAAAABBB` becomes `(6,A)(3,B)`.

### Key Concepts
- **Run**: A consecutive sequence of identical values
- **Encoding**: Aggregates runs into `(count, value)` pairs
- **Decoding**: Expands `(count, value)` pairs back to original data

## Efficiency Analysis

| Case          | Compression Ratio | Notes                          |
|---------------|-------------------|--------------------------------|
| Best Case     | 100%              | Uniform data (e.g., `AAAAA...`)|
| Worst Case    | 0%                | Alternating values (e.g., `ABABAB`) |
| Typical Case  | 50-75%            | Moderate repetition patterns |

## Applications

- **Graphics**: PCX/BMP bitmap compression
- **Sensory Data**: Encoding repetitive sensor readings
- **Text**: Compressing repeated characters in documents

## Lossless Preservation

RLE guarantees exact roundtrip identity when implemented correctly. Encoding followed by decoding always reconstructs the original input sequence.

## Implementation in Lateralus

The `stdlib/rle.ltl` module provides:
- `rle_encode/1` - Encodes a stream into run-length pairs
- `rle_decode/1` - Decodes run-length pairs back to original data
- `rle_roundtrip/1` - Verifies identity preservation

For practical examples, see `examples/rle_tutorial.ltl`.