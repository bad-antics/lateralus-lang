# Cutting batik panels on a repeating motif

A workshop needs 137 cm panels that all begin at the same point in a
32 cm pattern. A roll can begin partway through the pattern. Its phase
is the number of centimetres since the preceding motif boundary.

Take the earliest aligned cut that fits. Because the panels are identical,
delaying a cut by one repeat can only reduce the room left for later cuts.
Keep the tail intact when the next panel would not fit, even if there is
enough fabric to trim up to the next boundary.

For example, a 297 cm roll at phase zero yields two panels, separated
by 23 cm of trim. A 137 cm roll at phase 31 yields no panels because
the first centimetre would have to be trimmed.

## Reproduce

From this directory, use Python 3.10+, lateralus-lang 3.2.0 and a C99 compiler.

```sh
python reference.py
python -m lateralus_lang c batik.ltl -o batik.c
cc -O2 -std=c99 batik.c -o batik -lm
python verify.py ./batik
```

On Windows, use `zig cc -O2 -std=c99 batik.c -o batik.exe` and
`python verify.py batik.exe`. Set `PYTHONUTF8=1` if the CLI cannot print
its status message.

Both programs print the total panel count, trim in cm and unused tails
in cm, in that order, for the same 100,000 generated rolls.

```text
986985
21950655
7828355
```

The verifier checks five boundary cases and compares all reference rolls
against a closed-form calculation. It checks both programs against the
totals above, warms each once, then times ten runs each in alternating
order. Times include process startup and output capture but exclude
compilation. Run with Python assertions enabled.
