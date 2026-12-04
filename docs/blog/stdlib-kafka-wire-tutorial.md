# Apache Kafka Wire Protocol: Binary Framing, Varints, and Headers in Lateralus

## 1. Introduction

Every byte a Kafka client puts on the socket is dictated by the
[Kafka binary wire protocol](https://kafka.apache.org/protocol.html) — a
type-tagged, versioned serialization format that is deliberately *not*
self-describing. There is no protobuf, no JSON, and no field names on the
wire: a `STRING` is just an `INT16` length followed by UTF-8 bytes, and a
request is only meaningful because both sides agree on the API key, API
version, and header revision out of band.

Lateralus ships the primitive codecs in `stdlib/kafka_wire.ltl`: fixed-width
big-endian integers, LEB128 varints, ZigZag signed varints, classic and
compact strings, request headers v1/v2, and 4-byte length-prefixed framing.
This tutorial walks through each layer and pins the byte-level behaviour with
test vectors in `tests/stdlib_kafka_wire_tutorial.ltl`.

---

## 2. The Frame Envelope

Kafka is a TCP protocol. Every request and response is wrapped in a 4-byte
big-endian length prefix covering everything that follows:

```
[ INT32 length ][ request header ][ request body ]
```

`kafka_wire_frame_request(body)` emits exactly that prefix, and
`kafka_wire_parse_response_frame(buf, i)` reads a response frame back,
returning `[correlation_id, body_bytes, next_index]` so multiple frames can
be demultiplexed from a single stream.

---

## 3. Primitive Types

### 3.1 Fixed-width integers

`INT8/16/32/64` are two's-complement, **big-endian** — the opposite of x86
and most language defaults, which is the single most common source of
interoperability bugs:

```ltl
let b = kafka_wire_enc_i16(0x1234)   // -> [0x12, 0x34] = [18, 52]
let v = kafka_wire_dec_i32(buf, i)   // -> [value, next_index]
```

Note that decoders return a `[value, new_index]` pair rather than mutating
the buffer — the cursor is explicit, which makes nested structure parsing
trivial to compose.

### 3.2 UVARINT — unsigned LEB128

Lengths, array sizes, and compact-string prefixes use unsigned varints: 7
payload bits per byte, least-significant group first, high bit (`0x80`) as
the continuation flag.

| value  | bytes            |
|--------|------------------|
| 0      | `0x00`           |
| 127    | `0x7F`           |
| 128    | `0x80 0x01`      |
| 300    | `0xAC 0x02`      |
| 16384  | `0x80 0x80 0x01` |

### 3.3 VARINT — ZigZag signed integers

Signed values (timestamps deltas, offsets in compact records) are mapped to
unsigned space before LEB128 encoding so that small magnitudes of *either*
sign stay short:

$$Z(n) = \begin{cases} 2n & n \ge 0 \\ 2|n| - 1 & n < 0 \end{cases}$$

| n   | Z(n) | wire bytes |
|-----|------|------------|
| 0   | 0    | `0x00`     |
| 1   | 2    | `0x02`     |
| -1  | 1    | `0x01`     |
| -64 | 127  | `0x7F`     |
| 64  | 128  | `0x80 0x01`|

`kafka_wire_zz_encode` / `kafka_wire_zz_decode` expose the mapping
directly; `kafka_wire_enc_varint` / `kafka_wire_dec_varint` compose it with
LEB128.

### 3.4 Strings: classic vs compact

Kafka has two generations of string encoding, and mixing them up corrupts
the stream:

- **`STRING` / `NULLABLE_STRING`** — `INT16` byte length, `-1` means null.
  `"kafka"` → `00 05 6B 61 66 6B 61`.
- **`COMPACT_STRING` / `COMPACT_NULLABLE_STRING`** — UVARINT of
  `length + 1`, where `0` means null. The `+1` bias is what reserves zero
  for null, since a UVARINT cannot be negative. `"ab"` → `03 61 62`.

`enc_string`, `enc_nullable_string`, `enc_compact_string`, and their
`dec_*` counterparts cover all four cases, including the subtle
`""` vs `nil` distinction: an empty classic string is length `0`, a null
one is length `-1`; a compact empty string is `0x01`, a null one is `0x00`.

---

## 4. Request Headers: v1 vs v2

Every request body is preceded by a header. There is no explicit version
field for the *header itself* — the API version inside it determines which
header layout the broker expects:

- **Header v1** (non-flexible APIs):
  `api_key INT16 | api_version INT16 | correlation_id INT32 | client_id NULLABLE_STRING`
- **Header v2** (flexible APIs, version ≥ the API's flexible start):
  identical fields, but `client_id` is followed by a **tagged-fields
  section** — unknown extension fields Kafka reserves for forward
  compatibility. An empty section is the single byte `0x00` (UVARINT 0).

```ltl
let hdr = kafka_wire_request_header_v2(
    kafka_wire_api_metadata(),   // api_key = 3
    12,                          // api_version (flexible -> header v2)
    1000,                        // correlation_id
    "lateralus-consumer")        // client_id
```

That produces 13 bytes: `00 03 | 00 0C | 00 00 03 E8 | 00 12 "lateralus-consumer" | 00`.

The well-known API key constants (`api_produce()` = 0, `api_fetch()` = 1,
`api_metadata()` = 3, `api_heartbeat()` = 12, `api_api_versions()` = 18,
…) keep call sites readable.

---

## 5. Putting It Together

`examples/kafka_wire_tutorial.ltl` builds a minimal `API_METADATA` request
frame end to end:

```ltl
import kafka_wire

pub fn main() {
    let hdr  = kafka_wire_request_header_v2(kafka_wire_api_metadata(), 12, 1000, "lateralus-consumer")
    let body = kafka_wire_enc_compact_string("lateralus-demo")
    let frame = kafka_wire_frame_request(hdr + body)
    // -> INT32 length || header v2 || compact-string topic name
}
```

Responses are demultiplexed by `correlation_id`: pipelined requests on one
connection can complete out of order, and the correlation id echoed back in
the response header is the only thing tying a reply to its request.

---

## 6. What This Module Does Not Do (Yet)

`kafka_wire.ltl` is a *codec*, not a client: it has no sockets, no SASL, no
request-body schemas for each API key, and no record-batch (v2) format. The
intended layering is:

```
transport (TCP/TLS)  →  kafka_wire frame + header  →  per-API body codecs
```

A natural next step is a `kafka_client.ltl` that adds the Metadata/Produce/
Fetch body layouts on top of these primitives.

---

## 7. Running the Code

```bash
lateralus run examples/kafka_wire_tutorial.ltl
lateralus test tests/stdlib_kafka_wire_tutorial.ltl
lateralus check tests/stdlib_kafka_wire_tutorial.ltl
```

All pinned vectors are derived from the protocol specification itself —
byte order, LEB128 grouping, ZigZag parity, and the `length+1` compact-string
bias — so they double as an executable encoding of the spec.
