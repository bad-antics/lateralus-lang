# Standard Library Tutorial: `cbor`

The `cbor` module provides robust support for Concise Binary Object Representation (CBOR) as specified in RFC 7049 and RFC 8949. It allows Lateralus programs to encode and decode structured data efficiently into compact binary formats, making it ideal for network protocols, serialization, and storage.

## Overview

CBOR is designed to be small enough for small code and small messages while maintaining JSON-like data model expressiveness.

### Features
- **Zero-Copy / Low-Overhead Parsing:** Parse byte buffers directly into Lateralus algebraic data types or records.
- **Full Type Support:** Handles integers, byte strings, text strings, arrays, maps, tags, and primitive values (booleans, null, floats).
- **Pipeline Integration:** Seamlessly plugs into Lateralus pipeline operators (`|>` and `|?>`).

---

## Importing the Module

To use CBOR in your Lateralus program, import the `cbor` module from the standard library:

```lateralus
use stdlib.cbor
```

---

## Encoding Data

The `cbor.encode` function serializes any supported Lateralus value into a byte buffer (`Bytes`).

### Example: Encoding Primitives, Arrays, and Maps

```lateralus
use stdlib.cbor

fn main() {
    -- Construct a map representing a user record
    let user_record = {
        "id": 42,
        "username": "lateralus_dev",
        "active": true,
        "tags": ["core", "compiler"]
    }

    -- Encode to CBOR bytes
    let encoded_result = user_record |> cbor.encode

    match encoded_result {
        Ok(bytes) => {
            print("Successfully encoded user to {bytes.len()} bytes of CBOR")
        },
        Err(err) => {
            print("Failed to encode: {err}")
        }
    }
}
```

---

## Decoding Data

The `cbor.decode` function takes a byte buffer and attempts to reconstruct the original data structure, returning a fallible result (`Result<Value, CborError>`).

### Example: Decoding and Pattern Matching

```lateralus
use stdlib.cbor

fn process_incoming_packet(raw_bytes: Bytes) {
    let decoded = raw_bytes |>?> cbor.decode

    match decoded {
        Ok(val) => {
            print("Decoded CBOR value successfully.")
            -- Access map keys or pattern match on value variants
            match val {
                CborMap(map) => {
                    let user = map.get("username")
                    print("User: {user}")
                },
                _ => print("Expected a CBOR map")
            }
        },
        Err(err) => {
            print("Decoding failed due to malformed CBOR stream: {err}")
        }
    }
}
```

---

## Streaming and Chunked CBOR

For network applications or large payloads, `cbor.StreamEncoder` and `cbor.StreamDecoder` allow processing data incrementally without loading the entire payload into memory.

### Example: Streaming Encoder

```lateralus
use stdlib.cbor

fn stream_sensor_data() {
    let mut encoder = cbor.StreamEncoder.new()

    encoder.write_array_header(3)
    encoder.write_int(101)
    encoder.write_text("temperature")
    encoder.write_float(23.5)

    let final_bytes = encoder.finish()
    print("Streamed packet size: {final_bytes.len()} bytes")
}
```

---

## Error Handling

The `cbor` module uses Lateralus fallible pipelines and error types. Common error conditions include:
- `UnexpectedEof`: The byte slice ended prematurely while reading a multi-byte integer, string, or container.
- `InvalidTag`: Encountered an unsupported or malformed CBOR tag.
- `TrailingData`: Extra bytes remained in the buffer after successfully decoding a top-level item.

Always handle decoding errors gracefully using `try / recover` or fallible pipeline operators (`|?>`).