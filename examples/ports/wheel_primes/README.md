# Wheel Primes — Python to Lateralus Port

Idiomatic 6k±1 wheel primality, twin-prime counter, and rolling modular checksum over `[2, 500000]`.

## Files
- `reference.py` — Idiomatic Python 3 reference implementation (47 lines)
- `port.ltl` — Idiomatic Lateralus port (63 lines), compiles via `lateralus c`

## Reproduce & Verify
```bash
python3 examples/ports/wheel_primes/reference.py > /tmp/py_out.txt
python3 -m lateralus_lang c examples/ports/wheel_primes/port.ltl -o /tmp/wheel_primes.c
gcc -O3 /tmp/wheel_primes.c -o /tmp/wheel_primes_bin -lm
/tmp/wheel_primes_bin > /tmp/ltl_out.txt
diff -u /tmp/py_out.txt /tmp/ltl_out.txt
```

## Verified Output (Byte-Identical)
```
500000
41538
4565
456493764
```

## Wall-Time Benchmark (5 runs, median, Linux x86_64)
| Implementation | Median Wall Time | Speedup |
|---|---:|---:|
| Python 3.13 (`reference.py`) | 523.07 ms | 1.0x |
| Lateralus C (`lateralus c` + `gcc -O3`) | 28.93 ms | **18.1x** |
