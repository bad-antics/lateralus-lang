# Tutorial: stdlib/base58.ltl — Bitcoin Base58 Encoding, Leading Zeroes & Roundtrip Decoding

Base58 is a binary-to-text encoding scheme designed by Satoshi Nakamoto for Bitcoin. Its primary goals are readability, avoidance of visually ambiguous characters, and prevention of transcription errors (via omission of punctuation and similar-looking glyphs).

---

## 1. Mathematical Principles & Alphabet Selection

Unlike Base64 (which uses 64 characters: `A-Z`, `a-z`, `0-9`, `+`, `/`), **Base58** discards 6 characters to eliminate visual confusion:
- `0` (zero) and `O` (capital o)
- `I` (capital i) and `l` (lowercase L)
- `+` (plus) and `/` (slash)

The resulting Bitcoin Base58 alphabet contains exactly 58 characters:
```
123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz
```

### Radix-58 Division and Remainder Arithmetic
Encoding a large arbitrary-precision byte array into Base58 relies on radix conversion: treating the input byte string as a massive base-256 integer and repeatedly dividing by 58.

$$\text{Value} = b_0 \cdot 256^{n-1} + b_1 \cdot 256^{n-2} + \dots + b_{n-1}$$

At each step:
$$\text{quotient}, \text{remainder} = \lfloor \text{value} / 58 \rfloor, \text{value} \pmod{58}$$

---

## 2. Leading Zero Preservation (`'1'` Prefixes)

Standard big-endian integer conversion drops leading zero bytes (`0x00`), because $00 \cdot 256 = 0$. In Bitcoin addresses and hashes, leading zero bytes carry critical cryptographic significance (e.g. proof-of-work difficulty targets or network prefixes like `0x00` for mainnet P2PKH addresses).

To preserve leading zeroes:
1. Count the consecutive leading `0x00` bytes in the input buffer.
2. Prepend one `'1'` character in the resulting encoded string for each leading zero byte.

---

## 3. Comparison: Base58 vs Base64

| Property | Base58 | Base64 |
| :--- | :--- | :--- |
| **Alphabet Size** | 58 | 64 |
| **Ambiguous Chars** | Removed (`0, O, I, l, +, /`) | Included |
| **Padding** | None | Uses `=` padding |
| **Double-Click Select** | Clean (no punctuation) | Often broken by `+`, `/`, `=` |
| **Primary Use Case** | Cryptocurrency addresses, hashes | MIME, Web APIs, binary payloads |