# Amicable pairs

Prints every amicable pair with both members at most `10000`, followed by the scan limit and pair count.

## Reproduction

```console
python reference.py
PYTHONPATH=../../../.. python -m lateralus_lang run port.ltl
PYTHONPATH=../../../.. python -m lateralus_lang c port.ltl
gcc -O2 -std=c99 port.c -o port && ./port
```

On 2027-01-01 all three produced:

```text
220 284
1184 1210
2620 2924
5020 5564
6232 6368
10000 5
```

## Benchmark

Best of 7 on Linux: C99 `0.01s`, CPython `0.10s` (about `10x` faster).
