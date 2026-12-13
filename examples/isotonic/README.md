# Weighted isotonic regression

Fit a nondecreasing signal to short sequences of weighted observations. The pool-adjacent-violators algorithm starts with one block per observation. When the left block's weighted mean exceeds the right block's, combine their weight, weighted sum and sample count. Check the previous neighbor again after every merge. Each observation enters the stack once, so a window of length n takes O(n) time and O(n) auxiliary space.

For values `4, 2, 2, 6` and positive integer weights `1, 3, 1, 1`, the first three observations pool into a block with weighted sum 12, weight 5 and length 3. The final observation has weighted sum 6, weight 1 and length 1. The fitted values are therefore `2.4, 2.4, 2.4, 6`. Both implementations print these two triples, one integer per line, and then a checksum of 12,000 overlapping 24-observation fixtures. The checksum must equal **80813072**.

`reference.py` uses a Python stack of tuples and can fit any finite stream of positive-weight samples. `weighted_fit.ltl` specializes the demonstration to the 24-sample window, with three native integer arrays. Both compare the rational means by cross-multiplication. The fixture integers are small enough for every product and the accumulated checksum to fit in 64 bits.

From the repository root:

```sh
python examples/isotonic/reference.py
python -m lateralus_lang c examples/isotonic/weighted_fit.ltl -o weighted_fit.c
gcc -std=gnu99 -O2 weighted_fit.c -lm -o weighted_fit
./weighted_fit
```

On one Windows x64 machine with CPython 3.12.14 and MinGW GCC 8.1.0, the Python program took a median **327.5 ms** and the native build took **15.1 ms** (about **21.6x** faster). Measurements used a monotonic timer around each process from launch to exit. Eleven runs of each implementation alternated which implementation ran first. Compilation was excluded. The fixture inputs are embedded in both programs. Every run's full output matched. These measurements include process and interpreter startup and describe only this small-window program.
