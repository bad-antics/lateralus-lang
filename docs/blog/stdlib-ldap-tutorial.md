# LDAP v3 Wire Codec in Lateralus: stdlib/ldap.ltl

## 1. Introduction

`stdlib/ldap.ltl` is a minimal BER/DER codec for LDAP v3 (RFC 4511):
length forms, TLV encoding, primitive encoders, Bind/Unbind/Search
request builders, and response-envelope parsing. Transport is left
to the caller.

## 2. The `stdlib/ldap.ltl` API

| Function | Notes |
|---|---|
| `tag_*()` | BER tag constants (BOOLEAN=0x01 … SEQUENCE=0x30) |
| `enc_len(n)` | Short form `<128`; `0x81/0x82/0x83` long forms |
| `enc_tlv(tag, value)` | Tag + length + value concatenation |
| `enc_integer(v)` | DER integer with sign-padding zero byte |
| `enc_octet_string(s)` | UTF-8 bytes via `bytes_of` |
| `enc_boolean(b)` | `0xFF`/`0x00` |
| `enc_enumerated(v)` | INTEGER payload re-tagged `0x0A` |
| `decode_tlv(buf, i)` | `[tag, value_bytes, next_index]` |
| `bind_request(id, ver, dn, pw)` | Simple-auth BindRequest |
| `unbind_request(id)` | Empty UnbindRequest |
| `search_present(...)` | `(attr=*)` SearchRequest with scope |
| `scope_base/one/subtree()` | 0/1/2 |
| `parse_message(buf)` | `{message_id, op_tag, op_body}` |
| `int_from_bytes(b)` | Big-endian byte list → int |

## 3. Pinned Edge-Case Vectors

- **`enc_len` tiers**: `<128` short form; `128–255` → `[0x81, n]`;
  `256–65535` → `[0x82, hi, lo]`; larger → `[0x83, b2, b1, b0]`.
- **`enc_integer` sign-pads**: `128` → `[2,2,0,128]` (leading `0x00`
  keeps it positive); `0` is special-cased to `[2,1,0]`.
- **`bind_request(1,3,"cn=u","pw")` is byte-exact**:
  `[48,18, 2,1,1, 96,13, 2,1,3, 4,4,99,110,61,117, 128,2,112,119]`
  — APPLICATION-0 constructed tag `0x60`, simple-auth context `[0]`.
- **`unbind_request`** emits the fixed empty body `42 00`.
- **`parse_message` splits** SEQUENCE → INTEGER id + protocolOp TLV.
- **Quirk — negative integers crash** (issue #1085): `enc_integer`
  on `v < 0` produces an empty byte list then indexes `[0]`.
- **Quirk — password length is char count**: `enc_len(len(password))`
  counts characters while `bytes_of` emits UTF-8 bytes, so
  non-ASCII passwords produce a malformed TLV.
- **Quirk — `decode_tlv` misparses BER `0x80`**: indefinite-length
  form is read as `nlen=0`, yielding an empty value instead of an
  error; there are also no bounds checks on `buf`.

## 4. Runnable Example

`examples/ldap_tutorial.ltl` prints encoded primitives, a full
BindRequest, an UnbindRequest, a SearchRequest, and parses a
fabricated BindResponse — run with
`lateralus run examples/ldap_tutorial.ltl`.

## 5. Exercises

1. Add negative-integer support (two's-complement minimal bytes).
2. Fix `bind_request` to length passwords in UTF-8 bytes.
3. Implement `decode_tlv` bounds checks + indefinite-length `0x80`.
4. Write a SearchResult-entry parser for attribute value assertions.
