# Van Eck sequences from two starting terms

Start with 0, 0. The second zero follows the first by one step, so the
next term is 1. That 1 has no earlier occurrence, so the next term is 0.
The previous zero is now two steps back, giving 2.

Both programs print the first 16 terms of this sequence, one per line.
They also extend every ordered pair of seeds from 0 through 127 to a
length of 128, including the seeds. The final three lines give the total
number of zeros (507485), the sum of sequence maxima (1577374), and the
sum of final terms (120849) across all 16384 pairs.

## Reproduce

From the repository root with Python and GCC on PATH, run

    python examples/van_eck/benchmark.py

Set CC to select another GNU C99 compiler. The script runs the Lateralus
C backend, builds the generated C unchanged at -O2, and checks both
programs against the same expected output on every run. The expected
totals were independently checked by searching backward through each
prefix for the nearest equal term.

On Windows with Python 3.12.10 and MinGW GCC 6.3.0 at revision 8e7d3d0,
median elapsed time was 248.709 ms for Python and 16.487 ms for native
Lateralus (15.08x). The benchmark includes process startup and output,
excludes compilation, warms each program once and alternates execution
order over seven measured pairs. Results depend on the machine.

## Implementation

One-based positions reserve zero for unseen values. Look up the previous
position before recording the current one. Both implementations take
linear time per sequence. The Python generator streams terms to a
separate profiler. The native loop computes the same statistics directly.
The C backend lowers the literal to a fixed array of 128 integers. All
seeds fit and every generated distance is smaller than the sequence
length. Increase the array capacity if increasing either bound.
