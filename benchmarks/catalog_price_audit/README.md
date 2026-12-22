# Detecting large catalog markdowns

This port compares an upcoming catalog with the current prices. Flag a product when the new price is at most 70% of a positive old price. Multiplying by ten and seven keeps the decision exact even for a one-cent item. A zero base has no defined percentage, so it is skipped. Input prices are nonnegative integer cents.

The Python reference streams pairs. Lateralus generates the same pairs inside the loop to use constant storage. Both start at 12345 and apply the Park–Miller recurrence twice per row (multiplier 48271, modulus 2147483647). The first residue modulo 50000 gives the old price and the second modulo 60000 the new one. The million-row workload fits in signed 64-bit integers, including the intermediate products.

## Reproduce

In this directory, with lateralus-lang from commit 1d209fb9a045251d217693a14e0b3667f3c9de96 installed or the repository root on PYTHONPATH, run

```sh
python3 -m lateralus_lang c audit.ltl -o /tmp/price-audit.c
gcc -std=gnu99 -O2 /tmp/price-audit.c -lm -o /tmp/price-audit
python3 check.py /tmp/price-audit
```

The four lines of output give the flagged count (291597), sum of the flagged markdowns in cents (6311499098), largest markdown in cents (49910), and its first one-based row (538675). The sum is over one unit of each flagged item and does not estimate lost sales.

## Local result

Linux x86-64, CPython 3.12.3, GCC 13.3.0. Two warm-up runs per program, then ten measured runs each with alternating order. This includes process startup, data generation and output, excluding compilation. All 24 outputs matched byte for byte. The median was 300.761 ms for Python and 10.366 ms for native Lateralus (29.02×). This comparison includes Python generator overhead. It does not predict performance on other hosts or on CSV parsing.

| Run | Python (ms) | Native (ms) |
|---|---:|---:|
|1|311.900|10.501|
|2|307.142|10.392|
|3|289.446|10.340|
|4|299.038|12.008|
|5|300.533|10.305|
|6|303.005|10.270|
|7|289.470|9.649|
|8|301.024|10.649|
|9|300.989|10.306|
|10|299.124|13.798|

AI-assisted contribution for issue #2016. MIT license, as in the repository.
