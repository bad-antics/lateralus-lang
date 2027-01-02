# Formatting in Lateralus

`stdlib/fmt.ltl` is the string-shaping module: `pad_left`, `pad_right`,
`center`, `hex`, `bin`, `sprintf`. The compiler ships `pad_left`, `pad_right`,
`format_float`, and `format_int` as built-in shims.

## Pinned vectors

```lateralus
assert pad_left("7", 3, "0") == "007"        // zero-padding
assert pad_right("hi", 5, ".") == "hi..."    // right-justify with fill
assert format_float(3.14159, 2) == "3.14"    // two decimals, rounded
assert format_int(42, 5) == "   42"          // width-5, right-aligned
```

Every value is pinned in `tests/stdlib_fmt_tutorial.ltl`, so a compiler change
to rounding or alignment cannot drift silently.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_fmt_tutorial.ltl
python -m lateralus_lang run examples/fmt_tutorial.ltl
```
