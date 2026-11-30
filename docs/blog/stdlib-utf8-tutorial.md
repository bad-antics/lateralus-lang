# RFC 3629 UTF-8 Validation, Decoding & Unicode Invariants in Lateralus

> **Tutorial / Standard Library Design (`stdlib/utf8.ltl`)** — A deep dive into robust UTF-8 multi-byte encoding, validation rules, overlong sequence mitigation, surrogate pair handling, and Unicode scalar value decoding.

---

## 1. Introduction & RFC 3629 Specification

UTF-8 (Universal Character Set Transformation Format - 8-bit) is the dominant character encoding for the Web and modern operating systems. Defined in **RFC 3629** (which restricted Unicode to scalar values up to `U+10FFFF`), UTF-8 encodes every Unicode code point as a variable-length sequence of 1 to 4 bytes.

Lateralus provides zero-cost, memory-safe UTF-8 validation and decoding routines in the standard library (`stdlib/utf8.ltl`). This tutorial breaks down the bitmask structures, validation invariants, security edge cases, and practical usage within Lateralus programs.

---

## 2. Bitmask Structure & Byte Length Detection

UTF-8 uses prefix bits to signal how many bytes belong to a single character sequence:

| Code Point Range | Byte Length | Byte 1 (Binary) | Byte 2 (Binary) | Byte 3 (Binary) | Byte 4 (Binary) |
|---|---|---|---|---|---|
| `U+0000` .. `U+007F` | 1 byte | `0xxxxxxx` | — | — | — |
| `U+0080` .. `U+07FF` | 2 bytes | `110xxxxx` | `10xxxxxx` | — | — |
| `U+0800` .. `U+FFFF` | 3 bytes | `1110xxxx` | `10xxxxxx` | `10xxxxxx` | — |
| `U+10000` .. `U+10FFFF`| 4 bytes | `11110xxx` | `10xxxxxx` | `10xxxxxx` | `10xxxxxx` |

Every continuation byte must strictly match the binary pattern `10xxxxxx` (`0x80` to `0xBF`).

---

## 3. Security Invariants: Overlong Sequences & Surrogates

A robust UTF-8 decoder must reject malformed inputs that could otherwise bypass security filters, string length checks, or path traversal guards:

1. **Overlong Sequences**: Representing a character in more bytes than necessary (e.g., encoding `U+002F` `/` as a 2-byte sequence `C0 AF`). Lateralus rejects any multi-byte sequence whose resulting value could have been encoded in a shorter byte length.
2. **UTF-16 Surrogates (`0xD800` .. `0xDFFF`)**: RFC 3629 and the Unicode standard prohibit encoding surrogate codepoints in UTF-8 since they only exist for UTF-16 surrogate pairs.
3. **Out-of-Range Codepoints**: Any decoded value greater than `U+10FFFF` is invalid.

---

## 4. Runnable Example (`examples/utf8_tutorial.ltl`)

```lateralus
import stdlib.utf8

fn main() {
    let raw = "Hello, мир, 世界, 🚀!"
    let scalars = utf8.decode_stream(raw)
    println(format!("Decoded {} scalar codepoints.", scalars.len()))
}
```