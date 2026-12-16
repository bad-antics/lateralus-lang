# CRC-32 in Lateralus

`stdlib/crc.tl` implements CRC checksums. The CRC-32/ISO-HDLC check value is
the standard pinned vector every CRC implementation must reproduce:

## The fixed vector

```lateralus
assert crc32("123456789") == 0xcbf43926
assert crc32("") == 0x00000000
```

The check value `0xCBF43926` for the ASCII string `"123456789"` is the
reference value from the CRC catalogue — pinned in
`tests/stdlib_crc_tutorial.ltl` (inline-mirror implementation per runner gap
#260, pattern from `examples/spiral_ranking.ltl`).

## How it works

CRC-32 walks the message byte-by-byte, XORing into a running register and
shifting through the reflected polynomial `0xEDB88320`. Eight conditional
substitutions per byte — exact integer arithmetic, no rounding.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_crc_tutorial.ltl
python -m lateralus_lang run examples/crc_tutorial.ltl
```
