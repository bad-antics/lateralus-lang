# Seeded Randomness in Lateralus

`stdlib/random.tl` is the PRNG module: `random()`, `uniform`, `rand_int`,
`shuffle`, `choice`, `sample`, and `seed(s)`. Seeding makes the whole stream
reproducible — which is exactly what a pinned test vector needs.

## The fixed vector

```lateralus
seed(42)
let a = rand_int(1, 100)
let b = rand_int(1, 100)
// same seed, same stream — every run:
assert a == <pinned>
assert b == <pinned>
```

With `random_seed(42)` the compiler's built-in generator yields the stream
starting `82, 15, …` — pinned in `tests/stdlib_random_tutorial.ltl`, so the
generator cannot change under you silently.

## Deterministic helpers

`choice` and `shuffle` draw from the same stream: after a fixed seed their
outputs are pinned too.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_random_tutorial.ltl
python -m lateralus_lang run examples/random_tutorial.ltl
```
