# Run-Length Encoding in Lateralus

`stdlib/run_length.ltl` compresses runs of repeats: `encode_pairs` emits
`[value, count]` pairs, `encode_packed` flattens to alternating integers,
`decode_*` reverses both, and `ratio_permille` scores the win.

## The fixed vectors

```lateralus
assert encode_pairs([1, 1, 1, 2, 2]) == [[1, 3], [2, 2]]
assert encode_packed([7, 7, 7, 7]) == [7, 4]
assert decode_pairs([[1, 3], [2, 2]]) == [1, 1, 1, 2, 2]
assert ratio_permille(6, 2) == 666   //2 pairs →4000‰/6 →666‰
```

Round trip is the contract: `decode_pairs(encode_pairs(xs)) == xs` for any
list — all vectors pinned in `tests/stdlib_run_length_tutorial.ltl`
(inline-mirror per #260; `idiv` where the module's `/` would go float).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_run_length_tutorial.ltl
python -m lateralus_lang run examples/run_length_tutorial.ltl
```
