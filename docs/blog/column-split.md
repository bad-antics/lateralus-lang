# When does splitting a column pay for a second header?

A sensor resets its baseline halfway through an eight-sample window. Should you
store the halves separately? Try the [example](../../examples/column_split.ltl)
with the [frame of reference module](../../stdlib/frame_of_reference.ltl).

From the repository root in a POSIX shell, concatenate the module and example
so the runner sees the actual encode function without a package installation.

```sh
cat stdlib/frame_of_reference.ltl examples/column_split.ltl > split.ltl
PYTHONPATH=. python -m lateralus_lang run split.ltl
```

## Set a budget

Assume a fixed block length known to the reader, a four-byte minimum and a
one-byte width per block. Each block starts on a byte boundary. We compare
two layouts known in advance, so neither needs a length field. This is a
size estimate for that layout. The module itself returns unpacked deltas.

For each block, `encode(xs)` subtracts the smallest reading and reports the
width of the largest remaining delta. Multiply that width by the sample count.
Add seven and shift right three places to round up to whole bytes, then add
the five header bytes. Round each block separately.

## Predict the four output lines

Keep the left half at `[0, 1, 2, 3]`. Each row prints the whole cost first,
then the combined cost of the halves, in bytes.

| Right half | Whole width | One block | Two blocks |
| --- | ---: | ---: | ---: |
| [256, 257, 258, 259] | 9 | 14 | 12 |
| [16, 17, 18, 19] | 5 | 10 | 12 |

In the first row, 259 needs nine bits. Eight readings occupy nine payload
bytes. Splitting leaves deltas of 0 through 3 on both sides, so each side
needs one payload byte. Saving seven bytes pays for the extra five-byte header
with two bytes to spare.

In the second row the halves still take twelve bytes. The whole column now
needs just five payload bytes. Splitting saves three and spends five.

Try starting the right half at 64. The largest reading is 67, so the whole
width is seven bits. Both layouts cost twelve bytes. If your format also
stores a split position, charge it to the split layout before deciding.
