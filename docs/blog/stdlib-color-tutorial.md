# Colors in Lateralus

`stdlib/color.tl` packs RGBA colors into a single integer: `rgb(r, g, b)`
builds the packed value, `red`/`green`/`blue`/`alpha` extract the channels,
and `to_hex` renders `#rrggbb`.

## The fixed vectors

```lateralus
let c = rgb(255, 128, 0)     // orange
assert red(c) == 255
assert green(c) == 128
assert blue(c) == 0
assert to_hex(c) == "#ff8000"
```

Packing is `r << 16 | g << 8 | b` — exact and hand-checkable;
`tests/stdlib_color_tutorial.ltl` pins all five values (inline-mirror of the
module per runner gap #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_color_tutorial.ltl
python -m lateralus_lang run examples/color_tutorial.ltl
```
