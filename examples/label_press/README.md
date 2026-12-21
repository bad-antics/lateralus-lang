# Allocate four label orders to one sheet

A label shop combines four customer orders on one repeating print sheet. Each input gives the available slots followed by the four required label quantities. Every slot produces one label per sheet.

The five shop examples are a balanced 100-slot production run, a 96-slot run with a short fourth order of 750 labels, a 135-slot run with four prime order quantities, a four-slot boundary run that forces one slot per order, and a 66-slot run with four identical orders that creates multiple equally good assignments.

The three nested loops enumerate every positive assignment of the first three slot counts that leaves at least one slot for the fourth. The remaining slot count is determined uniquely. Consequently every feasible assignment is examined exactly once.

For each assignment, the maximum of the four ceiling divisions is the smallest sheet count that fulfills every order. The largest individual excess production is then calculated. Minimizing sheet count first and maximum overrun second gives the required production objective. Python compares complete tuples directly. Lateralus visits assignments in increasing lexicographic order and replaces the incumbent only on a strict improvement in either objective at its proper priority. Equal scores therefore retain the lexicographically smallest assignment.

The final example demonstrates the tie rule. Its winning assignment is 16, 16, 17, 17 with 1000 sheets and a maximum overrun of 1000 labels. The four-slot example requires 960 sheets and has a maximum overrun of 480 labels.

Both programs produce 30 integer lines with no headings or separators. Read each consecutive group of six lines as sheet count, maximum single-order overrun, first slot count, second slot count, third slot count and fourth slot count. Groups follow the input order.

The search takes cubic time in the slot count and constant auxiliary space. All supplied inputs and intermediate arithmetic fit signed 32-bit integers. The Lateralus source uses scalar integer bindings and integer division for the C target.

| Slots | Quantities | Sheets | Worst overrun | Allocation |
| --- | --- | --- | --- | --- |
| 100 | 24000, 25000, 26000, 25000 | 1000 | 0 | 24, 25, 26, 25 |
| 96 | 31000, 28000, 34000, 750 | 1000 | 1000 | 31, 29, 35, 1 |
| 135 | 1009, 2003, 3001, 4001 | 76 | 103 | 14, 27, 40, 54 |
| 4 | 480, 720, 960, 600 | 960 | 480 | 1, 1, 1, 1 |
| 66 | 16000, 16000, 16000, 16000 | 1000 | 1000 | 16, 16, 17, 17 |

## Reproduce

With the repository package installed or on PYTHONPATH, run these commands from this directory.

```sh
python3 -m lateralus_lang c press.ltl -o press.c
gcc -O2 -std=gnu11 press.c -o press -lm
python3 bench_press.py
```

The driver checks both outputs against all 30 expected integers on every invocation. It excludes one warm-up pair and alternates execution order. Wall time includes process startup and output capture, with compilation excluded.

On Ubuntu under WSL, Python 3.12.3 and GCC 13.3.0, the medians over seven timed runs were 0.235206 seconds for Python and 0.003598 seconds for the native binary (65.37× on this setup). Individual results will vary by machine.

Contributed under the repository MIT license with AI assistance.
