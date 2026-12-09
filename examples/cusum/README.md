# Finding sustained sensor drift

A sensor can stay inside its single-reading tolerance while a small bias
persists. The two-sided tabular CUSUM adds evidence for an upward shift
and a downward shift separately. Each reading is expressed as an integer
deviation from the sensor's target. With allowance 1, a deviation of +3
adds two to the upward sum. An opposing reading can erase earlier
evidence, and each sum has a floor of zero. Reaching six triggers an alarm
and resets that sum so the monitor can detect a later shift.

Run from the repository root, using a development installation of Lateralus:

```sh
python examples/cusum/reference.py
lateralus run examples/cusum/monitor.ltl
lateralus c examples/cusum/monitor.ltl -o cusum.c
cc -std=c99 -O2 cusum.c -o cusum -lm
python examples/cusum/verify.py ./cusum
```

On Windows, give the executable a `.exe` suffix in the last two commands.
The verifier checks the complete output on every run, warms both programs
once, alternates execution order, and reports median elapsed time over seven
runs, including startup. It excludes compilation.

Both programs print three integers per trace: upward alarms, downward
alarms, and the sum of the one-based upward alarm positions minus the
sum of the downward alarm positions.

| Input | Up | Down | Signed position sum |
| --- | ---: | ---: | ---: |
| `1, -1, 3, 3, 3, 0, -3, -3, -3` | 1 | 1 | -4 |
| Two million generated deviations, seed 17 | 99687 | 99595 | 105326441 |

In the short trace the first two readings stay within the allowance. The
three +3 readings then raise the upward sum to 2, 4 and 6, triggering at
position 5. The negative run triggers at position 9, giving 5 - 9 = -4.
The long trace adds repeating positive and negative shifts to identical
pseudorandom integer noise in both implementations. They process it in
one pass with constant auxiliary space.
