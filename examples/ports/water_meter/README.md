# Water-meter reconciliation across counter wraps and replacements

This example uses an illustrative policy. Readings are whole litres from a
fixed-width counter that wraps at `modulus` (10_000 here). Each interval
between consecutive readings is compared against a per-interval allowance
(6 litres here), and only the litres above the allowance are billed as
excess. A reading flagged as a meter replacement starts a fresh baseline:
the interval ending at it consumes nothing, so a new meter is never
mistaken for a consumption spike.

Worked case: with modulus 10_000 and readings 9998, 3, 11, the counter
wraps once (9998 -> 3 is 5 litres) and then rises to 11 (8 litres): 13
litres over two intervals. At 6 litres per interval the excess is 2
litres (0 + 2), not 1: each interval is clamped to zero excess on its own.

## Files

- `reference.py` — Python reference implementation and determinism sweep.
- `port.ltl` — Lateralus port with the same checks and the same sweep.

## Run and compare

From the repository root on Linux with Python 3 and GCC installed, run

```sh
p=examples/ports/water_meter
tmp=$(mktemp -d)
python3 -m lateralus_lang c "$p/port.ltl" -o "$tmp/port.c"
gcc -O3 "$tmp/port.c" -lm -o "$tmp/port"
python3 "$p/reference.py" > "$tmp/reference.txt"
"$tmp/port" > "$tmp/actual.txt"
diff -u "$tmp/reference.txt" "$tmp/actual.txt"
cat "$tmp/actual.txt"
```

`port.ltl` also runs unchanged under the interpreter:

```sh
python3 -m lateralus_lang run "$p/port.ltl"
```

Both programs check nine boundary cases before printing the report. On
failure Python raises an exception and the Lateralus port prints the
failing case number instead. The boundary checks cover the worked case
above, the exact-allowance edge (6 is not an excess, 7 is), the wrap
edge (9999 -> 0 is one litre), a meter replacement (100 -> 0 flagged as
a replacement consumes nothing), and an equal consecutive reading.

## Report

The sweep crosses a, b and c over `0, 1000, ..., 9000` with modulus
10_000 and allowance 6. The normal mode treats both intervals as counter
readings; the reset mode marks b as a fresh baseline so a -> b consumes
nothing and b -> c counts normally. The six output lines are:

1. normal intervals
2. normal litres consumed
3. normal excess litres
4. reset intervals
5. reset litres consumed (b -> c only)
6. reset excess litres

```text
2000
9000000
8989200
2000
4500000
4494600
```

## Invalid readings

`reference.py` rejects, rather than silently wrapping or clamping:

- readings outside `[0, modulus)` (negative or `>= modulus`),
- non-integer readings (float, bool, string, `None`),
- a non-positive modulus,
- a replacement index that is not an interior index of the reading list.

`usage(prev, cur, modulus, replaced=True)` returns 0 for a replacement
after validating both readings.
