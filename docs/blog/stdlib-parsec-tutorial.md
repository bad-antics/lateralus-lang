# Parser Combinators in Lateralus

`stdlib/parsec.ltl` implements the two classic composition operators over
predicate parsers: `choice` and `sequence`. A parser is just a function
`Token -> bool` that succeeds or fails on the current input — no state, no
backtracking machinery, just composition.

## Choice: try one parser, then the other

`choice(p, g)` returns a parser `q` that succeeds when `p` succeeds, and
otherwise defers to `g`:

```lateralus
assert choice(is_digit, is_plus, "7")   // true — p wins
assert choice(is_digit, is_plus, "+")   // true — falls through to g
assert choice(is_digit, is_plus, "x")   // false — neither succeeds
```

## Sequence: both must succeed

`sequence(p1, p2)` returns a parser `r` that succeeds only when `p1` succeeds
and then `p2` also holds on the same input:

```lateralus
assert sequence(is_digit, is_digit, "5")     // true
assert not sequence(is_plus, is_digit, "+")  // p1 ok, p2 fails on "+"
```

## Pinned vectors

`tests/stdlib_parsec_tutorial.ltl` pins exactly these truth tables, so the
composition semantics cannot drift silently:

```lateralus
return choice(is_digit, is_plus, "7")
    && not choice(is_digit, is_plus, "x")
    && sequence(is_digit, is_digit, "5")
    && not sequence(is_plus, is_digit, "+")
```

## Running the example

The runner does not yet resolve `import parsec` (issue #260), so — following
`examples/spiral_ranking.ltl` — `examples/parsec_tutorial.ltl` inlines a
faithful mirror of `choice` / `sequence` with an attribution header.

```text
python -m lateralus_lang check tests/stdlib_parsec_tutorial.ltl
python -m lateralus_lang run examples/parsec_tutorial.ltl
```
