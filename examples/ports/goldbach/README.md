# Goldbach port — Python → Lateralus ($25 port micro-bounty)

An idiomatic ~50-line Python program (74 lines total, 39 code lines
excluding docstrings, comments, and blanks) that checks the Goldbach
conjecture by trial division for every even `n` in `[4, 200000]`,
ported to Lateralus.

- `reference.py` — original Python implementation.
- `port.ltl` — Lateralus port mirroring the same algorithm exactly:
  same trial-division primality test, same search order (pair
  `(2, n - 2)` first, then odd primes in increasing order).

Both print three lines:

1. verified count,
2. largest even number with no representation found (0 if none),
3. checksum: sum of the smallest such prime over all verified `n`.

## Verification

```sh
python3 -m lateralus_lang c examples/ports/goldbach/port.ltl -o goldbach.c
gcc -O3 -std=c99 -o goldbach goldbach.c -lm

python3 examples/ports/goldbach/reference.py > ref.out
./goldbach > port.out
diff ref.out port.out   # byte-identical
```

Expected output (both programs):

```text
99999
0
1640434
```

## Benchmark

Median of 5 runs, this machine (Python 3.14.4, gcc -O3):

| Program | Median wall time |
|---|---|
| Python reference | 1.204 s |
| Compiled Lateralus (C backend) | 0.154 s |

The compiled Lateralus version is ~7.8× faster on wall time.
Compilation was timed separately (~0.25 s total for transpile + gcc -O3;
compile + run still beats Python by >3×).

Note: the C backend does not like `is_prime(p) and is_prime(n - p)`
between two `bool`-returning functions, so the inner test is nested
in `port.ltl`; the algorithm and search order are unchanged.
