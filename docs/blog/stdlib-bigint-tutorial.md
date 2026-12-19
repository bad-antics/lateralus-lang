# Big-Integer Addition in Lateralus

`stdlib/bigint.ltl` implements arbitrary-precision integers as an `Integer`
struct over a digit representation, with `MIN_VALUE` / `MAX_VALUE` constants
marking the native `int` range the module exists to escape. The current
module ships `add(a, b)` — an O(n + m) digit walk with carry — and this
tutorial pins exactly that algorithm.

## The carry algorithm

Addition walks both digit arrays in lockstep, summing `a[i] + b[i] + carry`,
emitting `sum % 10` and carrying `sum / 10` into the next position. When one
operand runs short, its digit reads as `0`; the loop runs one final iteration
while a carry remains:

```lateralus
// 999 + 1 = 1000 — the carry propagates through every position
assert add_digits([9, 9, 9], [1]) == [0, 0, 0, 1]
```

Digits are least-significant first, so the result `[0, 0, 0, 1]` reads as
`1000` from the right.

## Pinned vectors

The test file `tests/stdlib_bigint_tutorial.ltl` pins three cases — a full
carry chain, a carry-free sum, and a two-digit propagation:

```lateralus
assert add_digits([3, 2, 1], [6, 5, 4]) == [9, 7, 5]   // 123 + 456 = 579
assert add_digits([5, 9], [7, 1]) == [2, 1, 1]         // 95 + 17 = 112
```

A compiler change that alters the carry loop cannot pass these vectors
silently.

## Why the example inlines the core

The runner does not yet resolve `import bigint` (tracked in issue #260), so —
following the established pattern in `examples/spiral_ranking.ltl` —
`examples/bigint_tutorial.ltl` inlines a faithful mirror of the module's
add() loop with an attribution header. When import resolution lands, the
same vectors can call `bigint.add` directly.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_bigint_tutorial.ltl
python -m lateralus_lang run examples/bigint_tutorial.ltl
```
