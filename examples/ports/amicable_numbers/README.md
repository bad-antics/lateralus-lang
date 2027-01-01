# port-amicable-numbers

Lateralus port of an idiomatic ~40-line Python program: find all amicable
pairs with both members ≤ 10,000 (sum-of-proper-divisors, stdlib only).

Recurring micro-bounty: **$25** (see `BOUNTIES.md`).

## Files

- `reference.py` — the original Python program
- `port.ltl` — the Lateralus port; output is byte-identical to `reference.py`

## Verify

```sh
python -m lateralus_lang run examples/ports/amicable_numbers/port.ltl
python -m lateralus_lang c examples/ports/amicable_numbers/port.ltl -o port.c
gcc -O2 -o port_c99 port.c -lm
python examples/ports/amicable_numbers/reference.py
```

Expected output (identical for both):

```
limit = 10000
pairs = 5
220 284
1184 1210
2620 2924
5020 5564
6232 6368
```

## Wall-time benchmark

Windows 11, LLVM-MinGW `gcc -O2`, best of 7 runs for C, best of 3 for
CPython 3.14:

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c` + `gcc -O2`) | ~0.009 s |
| CPython 3.14 (`reference.py`) | ~0.188 s |

The compiled port is ~20× faster than the Python original.
