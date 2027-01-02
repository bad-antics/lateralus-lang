# Smith-number census — Python → Lateralus port

Recurring **$25 Python-port micro-bounty** (BOUNTIES.md → Recurring micro-bounties).
Claim issue: [#3542](https://github.com/bad-antics/lateralus-lang/issues/3542).

## What the program does

A *Smith number* is a composite whose decimal digits sum to the same total as
the digits of its prime factors, counted with multiplicity. 4 is the smallest
(`4 = 2 * 2`, and `4 = 2 + 2`); the classic large example is 4937775
(`3 * 5 * 5 * 65837`, both sides digit-sum to 42).

The scan factors every `n` in `4..99_999` by trial division, prints the first
ten Smith numbers and then the total count.

```
4
22
27
58
85
94
121
166
202
265
3294
```

## Files

| File | What it is |
|------|------------|
| `reference.py` | The Python 3 original (stdlib only, integer arithmetic). |
| `port.ltl` | The Lateralus port. Same algorithm, same output. |

## Reproduce

```sh
# Python original
python examples/ports/smith_numbers/reference.py

# Lateralus, interpreted (transpiled to Python)
python -m lateralus_lang run examples/ports/smith_numbers/port.ltl

# Lateralus → C99 → native binary
python -m lateralus_lang c examples/ports/smith_numbers/port.ltl -o /tmp/smith.c
gcc -O2 -std=c99 -o /tmp/smith /tmp/smith.c
/tmp/smith
```

All three produce byte-identical output; `diff` on the three runs is empty.

## Port notes

- **Integer division.** Lateralus `/` is float division (`9 / 2` is `4.5`), so
  every digit shift and factor division is written `int(x / d)`. `%` is
  already integer, and `d * d <= x` keeps the trial-division bound in integers
  (no `sqrt`).
- **Factor sum on the fly.** The Python original builds a `list` of prime
  factors and sums `digit_sum` over it; the port adds each factor's digit sum
  as it divides, so it needs no list at all.
- **`not` on a call result.** `if not is_composite(n)` transpiles to
  `ltl_unbox_bool((!is_composite(n)))` in the C backend, which does not
  compile (`incompatible type for argument 1 of 'ltl_unbox_bool'`). The guard
  is written positively instead — `if is_composite(n) { return ... }` — which
  both backends accept.
- **Range.** Both versions stay well inside a signed 64-bit integer: the
  largest value touched is the bound itself (100 000).

## Wall time

Windows 11, gcc 14.2.0 (w64devkit) `-O2 -std=c99`, best of 7 runs (includes
process spawn for both):

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c`) | ~72 ms |
| CPython 3.11 (`reference.py`) | ~1,152 ms |

~16× faster than the Python original.
