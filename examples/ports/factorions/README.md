# port-factorions

Lateralus port of an idiomatic ~35-line Python program: factorions —
numbers equal to the sum of the factorials of their decimal digits,
scanned up to 100,000.

Recurring micro-bounty: **$25** (see `BOUNTIES.md`).

## Files

- `reference.py` — the original Python program (stdlib only)
- `port.ltl` — the Lateralus port; output is byte-identical to `reference.py`

## Verify

```sh
python -m lateralus_lang run examples/ports/factorions/port.ltl
python -m lateralus_lang c examples/ports/factorions/port.ltl -o port.c
gcc -O2 -o port_c99 port.c -lm
python examples/ports/factorions/reference.py
```

Expected output (identical for both):

```
limit = 100000
count = 4
1
2
145
40585
```

## Wall-time benchmark

Windows 11, LLVM-MinGW `gcc -O2`, best of 7 runs for C, best of 5 for
CPython 3.14:

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c` + `gcc -O2`) | ~0.012 s |
| CPython 3.14 (`reference.py`) | ~0.153 s |

The compiled port is ~13× faster than the Python original.
