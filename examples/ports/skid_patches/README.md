# Fixed-gear skid patches

Compare the number of distinct rear tire contact points available at a fixed pedal position, or with either foot forward. This is a gearing calculation only. It assumes a fixed drivetrain with no slip.

Run from the repository root with Lateralus installed and a C99 compiler available.

```sh
python examples/ports/skid_patches/skid.py
lateralus c examples/ports/skid_patches/skid.ltl -o skid.c
cc -std=c99 -O2 skid.c -o skid -lm
./skid
python tests/test_skid_patches.py -v
python tests/test_skid_patches.py --benchmark
```

The test script also works from a source checkout using the project CLI module. Set CC to a compiler executable path if needed, including zig or zig.exe for Zig CC.

The report arguments are minimum and maximum front teeth, minimum and maximum rear teeth, then inclusive minimum and maximum ratios in hundredths. The default compares 40–56 teeth against 12–22 at ratios 2.50–3.20. Use positive tooth counts and small nonnegative ratio bounds. The table ends with a comment naming the first pair with the highest either-foot count, breaking ties by ascending front and then rear tooth count.

Reduce the gear ratio to p/q. One full crank turn moves the wheel by p/q turns, giving q positions before repeating. With either foot, half turns advance p/(2q). An odd p gives 2q positions and an even p gives q. For example, 48/16 gives 1 and 2, while 49/17 gives 17 and 34.

The tests use a separate simulation that tracks integer wheel positions until a position repeats. The large benchmark is a synthetic sweep of 1,500,000 candidate pairs at exactly 3.00. Only the entry point calls change for extra cases. Each workload has one warm-up pair and 11 timed pairs in alternating order. Wall time includes process startup and output capture, excludes compilation, and is reported only for verified results.
