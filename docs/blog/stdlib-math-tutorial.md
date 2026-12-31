# Numeric Math in Lateralus

`stdlib/math.ltl` gives you the everyday numeric toolkit: `abs_val`,
`floor`/`ceil`/`round_val`, `clamp`, `sign`, `lerp`, `hypot` (Newton
sqrt), `pow`, plus number theory (`factorial`, `gcd`).

## The fixed vectors

```lateralus
assert abs_val(-3.5) == 3.5
assert floor(-1.5) == -2 && ceil(1.2) == 2 && round_val(2.6) == 3
assert clamp(5, 0, 3) == 3.0 && clamp(-1, 0, 3) == 0.0
assert sign(-2.5) == -1 && sign(0) == 0
assert lerp(0, 10, 0.5) == 5.0
assert pow(2, 10) == 1024.0
assert factorial(5) == 120 && gcd(12, 18) == 6
assert hypot(3, 4) == 5.0        // Newton sqrt converges exactly here
```

`floor` rounds toward −∞ even for negatives (`-1.5 → -2`), `round_val`
is `floor(x + 0.5)`, and `clamp` is the config-safety workhorse.

## Pinned vectors

All nine shapes pinned in `tests/stdlib_math_tutorial.ltl`
(inline-mirror per #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_math_tutorial.ltl
python -m lateralus_lang run examples/math_tutorial.ltl
```
