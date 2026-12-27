# Odd-order magic square

Original Python reference implementation and equivalent Lateralus port for issue #3115. It generates magic squares of positive odd order with the Siamese method; every row, column, and diagonal sums to n(n^2+1)/2.

## Python

    python3 examples/magic_square/magic_square.py
    python3 examples/magic_square/test_magic_square.py

## Lateralus

    lateralus c examples/magic_square/magic_square.ltl -o magic_square.c
    gcc -O2 -o magic_square magic_square.c && ./magic_square

The Lateralus version stores the square row-major in a flat list.

## Benchmark

Compare median wall-clock time generating a 101 x 101 square, repeated runs, excluding compilation. No performance claim is made until both versions are measured on the same machine.

AI assistance was used to draft this implementation and its tests.
