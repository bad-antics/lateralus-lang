# QUIC Varints in Lateralus

`stdlib/quic.tl` implements RFC 9000 §16 variable-length integers — the
encoding every QUIC frame starts with. Two bits of the first byte declare
the length: `00` =1 byte (0–63), `01` =2 bytes (–16383), `10` =4 bytes
(–1073741823), `11` =8 bytes.

## The fixed vectors

```lateralus
assert enc_varint(63) == [63]            //0x3f — max1-byte value
assert enc_varint(64) == [0x40, 0x40]    // first2-byte value
assert dec_varint([0x40, 0x40], 0) == [64, 2]   // [value, bytes_consumed]
```

Round trip is the real law: `dec_varint(enc_varint(v),0)[0] == v` for every
boundary —63/64,16383/16384,1073741823/1073741824. All pinned in
`tests/stdlib_quic_tutorial.ltl` (inline-mirror per #260, `idiv` for the
big-endian shifts).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_quic_tutorial.ltl
python -m lateralus_lang run examples/quic_tutorial.ltl
```
