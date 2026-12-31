# Summatory Euler totient

Computes the sum of `phi(k)` for `k = 1..30000` by per-number trial division and prints the scan limit followed by the total.

## Reproduction

```console
python reference.py
PYTHONPATH=../../../.. python -m lateralus_lang run port.ltl
PYTHONPATH=../../../.. python -m lateralus_lang c port.ltl
gcc -O2 -std=c99 port.c -o port && ./port
```

On 2027-01-01 all three produced:

```text
30000
273571774
```
