# Bit Manipulation in Lateralus: stdlib/bitops.ltl

## 1. Introduction

`stdlib/bitops.ltl` is a pure-Lateralus bit toolkit — no FFI, no
compiler intrinsics. All operations work on `u64`/`u32`/`u16` values
and cover flag manipulation, bit-field packing, population counts,
byte swaps, rotations, and power-of-two helpers.

## 2. Value Shapes

| Type | Functions |
|---|---|
| `u64` | `bit_set`, `bit_clear`, `bit_toggle`, `bit_test`, `extract_bits`, `insert_bits`, `popcount`, `clz`, `ctz`, `highest_bit`, `lowest_bit`, `bswap64`, `rotl64`, `rotr64`, `mask`, `is_power_of_2`, `next_power_of_2`, `log2` |
| `u32` | `bswap32`, `rotl32`, `rotr32` |
| `u16` | `bswap16` |
| `bool`/`u32`/`int` | `bit_test`, `popcount`, `clz`, `ctz`, `log2` return counters |

## 3. Pinned Edge-Case Vectors

- **`bit_*`(val, n)**: `n` is the bit index; `bit_set(0,3)` → `8`,
  `bit_test` returns bool.
- **`extract_bits(val,pos,width)`**: `(val >> pos) & ((1<<width)-1)`.
  `extract_bits(0b10110101, 4, 2)` → `2`.
- **`insert_bits(val, field, pos, width)`**: clears the target field
  then ORs `field & mask` shifted into place.
- **`popcount`** counts set bits (SWAR-free loop): `popcount(0)` → `0`,
  `popcount(0xFFFF…)` → `64`.
- **`clz`/`ctz`** return `64` for input `0` — **not** an error.
- **`highest_bit`/`lowest_bit`** return `-1` for `0`, else the index
  of the top/bottom set bit (`highest_bit(8)` → `3`).
- **`bswap16/32/64`** reverse byte order: `bswap32(0x12345678)` →
  `0x78563412`.
- **Rotates mask the count**: `rotl32(val, n)` uses `n & 31`,
  `rotl64` uses `n & 63` — `rotl32(5,32)` → `5`, `rotl64(7,64)` → `7`.
  `rotl32(0x80000000,1)` → `1` (MSB wraps to LSB).
- **`next_power_of_2`** is the classic `x |= x>>1 … x+1` smear — it is
  **identity on exact powers of two**: `next_power_of_2(8)` → `8`,
  `next_power_of_2(9)` → `16`, `next_power_of_2(0)` → `1`.
- **`log2`** is floor(log2): `log2(9)` → `3`, `log2(0)` → `0`.

## 4. Runnable Example

`examples/bitops_tutorial.ltl` builds a flags word, packs a 10-bit
header field, scans bit positions, and demos byte-swap/rotate/
power-of-two helpers — run with
`lateralus run examples/bitops_tutorial.ltl`.

## 5. Exercises

1. Write `parity(val)` using `popcount(val) & 1`.
2. Implement `bit_reverse64` via `bswap64` + nibble swaps.
3. Build a `BitVec` struct wrapping u64 with named flag constants.
4. Add `isqrt` using `highest_bit`/`log2` Newton iteration.
