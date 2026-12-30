# Cyclic reservoir sizing

How much water must a lossless reservoir hold to meet constant daily demand when a year repeats? Surplus can spill. The starting level can be chosen for steady operation. Return -1 if annual demand exceeds supply.

The Python reference scans two copies of a year. The Lateralus port streams it once in O(n) time and O(1) extra space. For each day, add demand minus inflow. The largest interval sum is the storage needed to bridge the worst dry spell. Track the best linear interval by subtracting the lowest balance seen so far from the current balance. A spell crossing the boundary joins the best prefix and suffix. If they overlap, their sum is the overlap plus the nonpositive annual total, so it cannot beat the best linear interval.

For example, [0, 3] at demand 1 needs one unit carried into day one. For [1, 8, 2, 1] at demand 3 the last two days and first day need five units together.

## Inputs

With bits = 0, storage(initial, demand, days, bits) generates the same sequence as scenario() from the low 16 bits of the seed. With bits = 1..30 it reads packed daily inflows, least significant first, zero padded. For instance storage(12, 1, 2, 2) represents [0, 3]. Keep the payload within 63 bits and all arithmetic within signed 64-bit range. Negative arguments, zero days and bits above 30 return -2.

## Reproduce

With lateralus-lang 3.2.0 installed and Zig on PATH, run:

    python verify.py zig

The verifier compiles a test driver and the unchanged benchmark via the C backend and Zig cc -O2. It compares 349,520 small cases against both the reference and direct circular enumeration. It then times 4,096 generated years of 365 days each, checking checksum 1103749 on every run. Medians include process startup and generation, exclude compilation and one warm-up, and alternate execution order over ten rounds. Python builds a list while the port streams readings, so timings include the algorithm and representation changes.
