#!/usr/bin/env python3
"""Trading risk and position sizing — Python reference (lateralus-lang#3016).

All money values are account currency; prices are per unit.  Risk is the
distance from entry to stop, so a position sized on risk loses at most
`risk_amount` when the stop is hit (fees and slippage excluded).

    units        = equity * risk_pct / 100 / |entry - stop|
    notional     = units * entry
    reward_risk  = |target - entry| / |entry - stop|
    profit       = units * |target - entry|
    loss         = units * |entry - stop|
    breakeven_wr = 1 / (1 + reward_risk)          (fraction of wins needed)
    expectancy   = win_rate * profit - (1 - win_rate) * loss
    r_multiple   = (exit - entry) / |entry - stop|  (long when target > entry)

`plan()` returns a dict; `simulate()` replays a deterministic stream of
scenarios and returns aggregate totals so the two implementations can be
compared on identical work.
"""


def plan(equity, risk_pct, entry, stop, target, win_rate=0.5):
    per_unit = abs(entry - stop)
    risk_amount = equity * risk_pct / 100.0 if equity > 0 and risk_pct > 0 else 0.0
    units = risk_amount / per_unit if per_unit > 0 else 0.0
    rr = abs(target - entry) / per_unit if per_unit > 0 else 0.0
    profit = units * abs(target - entry)
    loss = units * per_unit
    breakeven = 1.0 / (1.0 + rr) if rr > 0 else 0.0
    expectancy = win_rate * profit - (1.0 - win_rate) * loss
    return {
        "risk_amount": risk_amount,
        "units": units,
        "notional": units * entry,
        "reward_risk": rr,
        "profit": profit,
        "loss": loss,
        "breakeven_win_rate": breakeven,
        "expectancy": expectancy,
    }


def r_multiple(entry, stop, exit_price):
    per_unit = abs(entry - stop)
    return (exit_price - entry) / per_unit if per_unit > 0 else 0.0


def simulate(n, seed=42, equity=10_000.0, risk_pct=1.0):
    """Deterministic LCG scenario stream; returns (total_units, total_profit)."""
    state = seed
    total_units = 0.0
    total_profit = 0.0
    for _ in range(n):
        state = (state * 1103515245 + 12345) % 2147483648
        entry = 50.0 + (state % 10_000) / 100.0
        stop = entry - 0.5 - (state % 300) / 100.0
        target = entry + 1.0 + (state % 500) / 100.0
        p = plan(equity, risk_pct, entry, stop, target)
        total_units += p["units"]
        total_profit += p["profit"]
    return total_units, total_profit


if __name__ == "__main__":
    case = dict(equity=10_000.0, risk_pct=1.0, entry=100.0, stop=95.0, target=110.0)
    p = plan(**case)
    print("pinned", {k: round(v, 6) for k, v in p.items()})
    print("r_multiple", r_multiple(100.0, 95.0, 110.0))
    print("simulate", simulate(200_000))
