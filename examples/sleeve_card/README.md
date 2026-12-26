# A sleeve card from three numbers

A sleeve needs 38 stitches at the cuff and 46 at the top, spread over 20 rows. With row 1 on the right side and one change at each edge, mark rows **3, 7, 13 and 17**. The stitch counts after those rows are **40, 42, 44 and 46**. For a top-down sleeve, reverse the two counts. The row positions stay the same.

Run these commands from this directory with the repository's Python package installed. The comparison needs Python 3.10+ and a C99 compiler.

```sh
python sleeve.py
python -m lateralus_lang c sleeve.ltl -o sleeve.c
cc -std=c99 -O2 sleeve.c -o sleeve
./sleeve
python compare.py --cc cc
```

For Zig, use `python compare.py --cc zig`. To make a different card, change the three arguments in the final `print_card` call in either program. Rebuild the native version after editing it. The Python generator is also usable directly.

```python
from sleeve import schedule
print(list(schedule(38, 46, 20)))  # [4, 3, 40, 7, 42, 13, 44, 17, 46]
print(list(schedule(13, 7, 5)))    # [3, 1, 11, 3, 9, 5, 7]
```

The first line is the number of changes. Each following pair of lines gives a row and the count after it. Zero means knit straight. A single -1 means the requested shape cannot be worked under these assumptions.

## Why the row labels work

There are `S = ceil(rows / 2)` right-side slots. For `K` paired changes, divide those slots into K equal sections. Take each midpoint, rounding down to a zero-based slot. For an exact boundary this chooses the slot on its right. Turn slot j into row `2j + 1`. When K is at most S, adjacent midpoints are at least one slot apart. No row needs a double increase on one edge.

Inputs are whole numbers. Keep counts between 2 and 1,000,000 and row totals between 0 and 1,000,000. In that range products fit a signed 64-bit integer. An odd stitch difference, insufficient right-side rows, fewer than two stitches or negative rows produce -1. There is no shaping across wrong-side rows. The tool plans counts, leaving the choice of knitting technique to the maker.

## Reproducing the comparison

The script runs the shipped example, two Lateralus checks and 1,815 cases, including impossible schedules. A separate oracle walks odd rows and tracks when a section midpoint is crossed. For the timed batch it substitutes a loop for the native example entry point. Both programs print every change for the same 8,192 inputs. Each run must match all 511,272 bytes after CRLF normalization.

A local CPU-only run used CPython 3.14.6, Lateralus revision `6005e44` and Zig 0.14.1 as the C compiler. After one warm run per executable, the driver started a fresh process each time and alternated order over nine pairs. Median wall time was 0.38180 s for Python and 0.13899 s for compiled Lateralus, a ratio of 2.75. This includes startup, formatting and pipe I/O. Compilation, input verification and output comparisons are outside the timer. Results will vary with the host and runtime.

The example and checks are original contributions under the project's MIT license.
