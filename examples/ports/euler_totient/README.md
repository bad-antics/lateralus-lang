# port-euler-totient

Lateralus port of an idiomatic ~35-line Python program: summatory Euler
totient — sum of φ(k) for k = 1..30,000, with φ computed per number by
trial division over prime factors.

Recurring micro-bounty: **$25** (see `BOUNTIES.md`).

## Files

- `reference.py` — the original Python program (stdlib only)
- `port.ltl` — the Lateralus port; output is byte-identical to `reference.py`

## Verify

```sh
python -m lateralus_lang run examples/ports/euler_totient/port.ltl
python -m lateralus_lang c examples/ports/euler_totient/port.ltl -o port.c
gcc -O2 -o port_c99 port.c -lm
python examples/ports/euler_totient/reference.py
```

Expected output (identical for both):

```
n = 30000
summatory_totient = 273571774
```

## Wall-time benchmark

Windows 11, LLVM-MinGW `gcc -O2`, best of 7 runs for C, best of 3 for
CPython 3.14:

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c` + `gcc -O2`) | ~0.011 s |
| CPython 3.14 (`reference.py`) | ~0.306 s |

The compiled port is ~29× faster than the Python original.
