# Trading risk and position sizing (#3016)

Python reference and Lateralus port for the recurring Python-port bounty in
[bad-antics/lateralus-lang#3016](https://github.com/bad-antics/lateralus-lang/issues/3016).

## Problem

Given account equity, risk percentage, entry, stop and target, report:

- risk amount (`equity * risk_pct / 100`),
- position size in units (`risk_amount / |entry - stop|`),
- notional value, reward:risk ratio,
- profit at target and loss at stop,
- break-even win rate (`1 / (1 + reward:risk)`),
- expectancy at a given win rate (`win_rate * profit - (1 - win_rate) * loss`),
- R-multiple for an exit price (`(exit - entry) / |entry - stop|`).

Works for long and short setups because all price distances use the absolute
value; `entry == stop` is treated as zero risk (zero size). Fees and slippage
are excluded by design.

Pinned vector from the issue:

```
equity=10000 risk_pct=1 entry=100 stop=95 target=110
risk_amount=100 units=20 notional=2000 reward_risk=2.0
profit=200 loss=100 breakeven_win_rate=0.3333333333333333 expectancy=50.0
r_multiple=2.0
```

## Files

- `trading_risk.py` — ~50-line Python reference: `plan()`, `r_multiple()`,
  `simulate()` (deterministic LCG scenario stream).
- `trading_risk.ltl` — Lateralus port: one function per output, plus
  `simulate_units()` / `simulate_profit()` mirroring the Python stream.
- `test_trading_risk.py` — 9 tests: pinned vector, short side, zero/negative
  inputs, target == entry, expectancy sign, 2000 randomized cases against an
  independent oracle, determinism, and parity with the `.ltl` port (including
  both 200 000-scenario totals).

## Verification

```
$ python3 examples/trading_risk/test_trading_risk.py
...
OK: 9 tests passed

$ lateralus run examples/trading_risk/trading_risk.ltl
100.0
20.0
...
13001589.653815754
44592747.41643095
```

The C backend is also exercised:

```
$ lateralus c examples/trading_risk/trading_risk.ltl -o tr.c
$ clang -O2 -std=c99 -o tr tr.c -lm
$ ./tr
10020200022001000.3333333333333333150213001589.65381575444592747.41643095
```

Every value matches the interpreter and the Python reference (the C binary
prints without separators).

## Wall-time comparison (identical inputs)

200 000 deterministic scenarios (`seed=42`, `equity=10000`, `risk_pct=1`),
checksums compared before timing. Python median of 3 runs; C binary median of
3 runs, compilation excluded. The C entry point runs both aggregate passes
(`simulate_units` and `simulate_profit`, 2 x 200 000 iterations) while Python
computes both totals in one pass, so the speedup below is conservative.

| Path | Median wall time |
|---|---|
| Python `simulate(200000)` (CPython 3.15) | 0.1004 s |
| `lateralus c` + `clang -O2`, both totals | 0.0031 s |
| Speedup | ~32x |

## Toolchain notes found while porting

These are pre-existing C-backend limits, not issues in this example:

- `abs(float)` lowers to C `abs()` (integer), truncating fractional values;
  the port uses a small `magnitude()` helper instead. This silently changed
  the 200 000-scenario totals until fixed — worth a backend bug report.
- String concatenation inside `print(...)` emits `ltl_value_to_str` calls
  that do not compile, so `main()` prints numbers only.
- `for i in 0..n` lowered to an uninitialised list and segfaulted, so the
  port uses `while` loops.
