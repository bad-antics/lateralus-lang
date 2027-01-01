# port-happy-numbers

Lateralus port of an idiomatic ~40-line Python program: happy numbers —
numbers whose repeated digit-square sum reaches 1, scanned up to
100,000.

Recurring micro-bounty: **$25** (see `BOUNTIES.md`).

## Files

- `reference.py` — the original Python program (stdlib only)
- `port.ltl` — the Lateralus port; output is byte-identical to `reference.py`

## Verify

```sh
python -m lateralus_lang run examples/ports/happy_numbers/port.ltl
python -m lateralus_lang c examples/ports/happy_numbers/port.ltl -o port.c
gcc -O2 -o port_c99 port.c -lm
python examples/ports/happy_numbers/reference.py
```

Expected output (identical for both):

```
limit = 100000
count = 14377
1
7
10
13
...
```

## Wall-time benchmark

Windows 11, LLVM-MinGW `gcc -O2`, best of 5 runs for C, best of 3 for
CPython 3.14:

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c` + `gcc -O2`) | ~0.248 s |
| CPython 3.14 (`reference.py`) | ~2.450 s |

The compiled port is ~10× faster than the Python original.
