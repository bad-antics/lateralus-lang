# QUIC Wire Format in Lateralus: stdlib/quic.ltl

## 1. Introduction

`stdlib/quic.ltl` is a wire-format primer for QUIC (RFC 9000): the
62-bit variable-length integer codec from §16, long/short header
discrimination and field extraction, and STREAM frame tag
composition. Header protection and packet-number decoding are
explicitly out of scope.

## 2. The `stdlib/quic.ltl` API

| Function | Notes |
|---|---|
| `enc_varint(v)` | 1/2/4/8-byte encoding; top two bits of first byte encode length |
| `dec_varint(buf, i)` | Returns `[value, bytes_consumed]`; reads `buf[i]` |
| `header_form(b0)` | Bit 7: 1 = long header, 0 = short header |
| `fixed_bit(b0)` | Bit 6: header-form fixed bit |
| `long_packet_type(b0)` | Bits 5-4: 0=Initial, 1=0-RTT, 2=Handshake, 3=Retry |
| `pkt_type_*()` | Constants 0–3 |
| `parse_long_header(buf)` | Map: type/version/dcid/scid/token/length/payload_offset |
| `parse_short_header(buf, dcid_len)` | Map: spin_bit/key_phase/dcid/payload_offset |
| `frame_*()` | Frame type constants (PADDING=0 … CONNECTION_CLOSE=0x1c) |
| `stream_frame_tag(off, has_len, fin)` | `0x08 | OFF<<2 | LEN<<1 | FIN` |

## 3. Pinned Edge-Case Vectors

- **Varint tiers are exact**: `0..63` → 1 byte; `64..16383` → 2 bytes
  with `0x40` prefix bits; `16384..2^30-1` → 4 bytes with `0x80`;
  `2^30..2^62-1` → 8 bytes with `0xC0`. Boundary vectors:
  `enc_varint(16383) = [127,255]`, `enc_varint(16384) =
  [128,0,64,0]`, `enc_varint(2^62-1)` = eight `0xFF` bytes.
- **`dec_varint` returns bytes consumed**, so callers can walk a
  buffer: `dec_varint([9,9,64,65], 2) = [65, 2]`.
- **`parse_long_header` reads token only for Initial** — every other
  long-header type yields `token = []`.
- **Short headers are not self-describing** — `dcid_len` must come
  from connection state; `payload_offset = 1 + dcid_len`.
- **Quirk — no bounds checks** (issue #1081): `dec_varint` and
  `parse_long_header` index `buf` directly; truncated input reads
  past the end instead of failing cleanly.
- **Quirk — Retry parses a Length field**: `parse_long_header`
  reads the length varint for type 3 (Retry) even though RFC 9000
  Retry packets have no Length field.
- **Quirk — CID length unchecked**: `dcil`/`scil` bytes above 20
  are accepted although RFC 9000 §17.2 caps connection IDs at 20
  bytes.
- **`stream_frame_tag` bit order**: OFF→0x04, LEN→0x02, FIN→0x01 on
  the `0x08` STREAM base.

## 4. Runnable Example

`examples/quic_tutorial.ltl` round-trips varints across all tiers,
parses a hand-built Initial header and a short header, and prints
STREAM frame tags — run with `lateralus run examples/quic_tutorial.ltl`.

## 5. Exercises

1. Add bounds checks returning `nil`/error maps for truncated input.
2. Implement `parse_retry` correctly (no Length field; integrity tag).
3. Write `encode_long_header` as the inverse of `parse_long_header`.
4. Decode the packet-number field per §17.1 (after header protection
   removal).
