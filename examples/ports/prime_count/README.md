# port-prime-count

Lateralus port of an idiomatic ~40-line Python program: count the primes
≤ 300,000 by trial division and print their count and sum.

Recurring micro-bounty: **$25** (see `BOUNTIES.md`).

## Files

- `reference.py` — the original Python program (stdlib only)
- `port.ltl` — the Lateralus port; output is byte-identical to `reference.py`

## Verify

```sh
# Lateralus (interpreter)
python -m lateralus_lang run examples/ports/prime_count/port.ltl

# Lateralus → C99 → native binary
python -m lateralus_lang c examples/ports/prime_count/port.ltl -o port.c
gcc -O2 -o port_c99 port.c -lm

# Reference
python examples/ports/prime_count/reference.py
```

Expected output (identical for both):

```
n = 300000
primes = 25997
sum = 3709507114
```

## Wall-time benchmark

Windows 11, LLVM-MinGW clang (gcc driver) `-O2`, best of 7 runs for C,
best of 3 for CPython 3.14:

| Backend | Wall time |
|---------|-----------|
| C99 binary (`lateralus c` + `gcc -O2`) | ~0.017 s |
| CPython 3.14 (`reference.py`) | ~0.406 s |

The compiled port is ~24× faster than the Python original.
