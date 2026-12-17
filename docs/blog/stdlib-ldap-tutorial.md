# LDAP BER Encoding in Lateralus

`stdlib/ldap.tl` implements the BER/TLV wire format LDAP speaks: tag bytes
(`tag_integer`=0x02, `tag_sequence`=0x30, `tag_set`=0x31 …), length encoding
(`enc_len`), and TLV composition (`enc_tlv`).

## The fixed vectors

```lateralus
assert tag_integer() == 0x02
assert tag_sequence() == 0x30
assert enc_len(127) == [127]          // short form: one byte
assert enc_len(128) == [0x81, 0x80]   // long form,1-byte length
assert enc_len(300) == [0x82, 0x01, 0x2c]  // long form,2-byte length
assert enc_tlv(0x02, [0]) == [0x02, 0x01, 0x00]  // INTEGER0
```

BER lengths below128 are a single byte;128–255 use `0x81` + byte; larger
use `0x82` + big-endian half. `enc_tlv` glues tag + length + value — the
whole LDAP message is those three pieces nested.

## Pinned vectors

`tests/stdlib_ldap_tutorial.ltl` pins all six values above (inline-mirror per
runner gap #260 — note the module source needs `idiv` where `/` would go
float in the runner).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_ldap_tutorial.ltl
python -m lateralus_lang run examples/ldap_tutorial.ltl
```
