# Bit Operations in Lateralus

`stdlib/bitops.ltl` wraps the classic integer-bit toolkit: `bit_set`,
`bit_clear`, `bit_toggle`, `bit_test`, `extract_bits`, `insert_bits`,
`popcount`, and `clz`. Every operation is pure integer arithmetic with exact,
hand-checkable results.

## The fixed vectors

```lateralus
assert bit_set(1, 3) == 9        // 0b0001 → 0b1001
assert bit_clear(9, 0) == 8      // 0b1001 → 0b1000
assert bit_test(9, 3) == true
assert popcount(0b1111) == 4
```

`extract_bits(val, pos, width)` slices a field; `insert_bits` splices it back —
the pair round-trips:

```lateralus
let v = insert_bits(0, 0b1011, 4, 4)   // field at bit4
assert extract_bits(v, 4, 4) == 0b1011
```

## Pinned vectors

`tests/stdlib_bitops_tutorial.ltl` pins the truth table above (inlined mirror
of the module — `import bitops` does not resolve in the runner yet, issue
#260, same pattern as `examples/spiral_ranking.ltl`).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_bitops_tutorial.ltl
python -m lateralus_lang run examples/bitops_tutorial.ltl
```
