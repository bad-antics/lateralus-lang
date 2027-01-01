# Service outages

Detects synthetic services whose health-check trace contains three or more consecutive failures. Each detected outage prints the service ID and the length of its longest failing run, followed by totals.

## Reproduction

```console
python reference.py
PYTHONPATH=../../../.. python -m lateralus_lang run port.ltl
PYTHONPATH=../../../.. python -m lateralus_lang c port.ltl
gcc -O2 -std=c99 port.c -o port && ./port
```

On 2027-01-01 all three ended with:

```text
28
157507
```

## Benchmark

Best of 7 on Linux: C99 `0.002s`, CPython `0.024s` (about `12x` faster).
