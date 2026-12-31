#!/usr/bin/env python3
"""Tests for the trading risk / position sizing example (issue #3016).

Covers pinned vectors, the formulas, edge cases, and a deterministic
randomized cross-check against an independent oracle that recomputes each
quantity from first principles.
"""
import math
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trading_risk import plan, r_multiple, simulate  # noqa: E402


def oracle(equity, risk_pct, entry, stop, target, win_rate):
    per_unit = math.fabs(entry - stop)
    risk_amount = equity * risk_pct / 100.0 if equity > 0 and risk_pct > 0 else 0.0
    units = risk_amount / per_unit if per_unit > 0 else 0.0
    rr = math.fabs(target - entry) / per_unit if per_unit > 0 else 0.0
    profit = units * math.fabs(target - entry)
    loss = units * per_unit
    be = 1.0 / (1.0 + rr) if rr > 0 else 0.0
    return dict(risk_amount=risk_amount, units=units, notional=units * entry,
                reward_risk=rr, profit=profit, loss=loss,
                breakeven_win_rate=be, expectancy=win_rate * profit - (1 - win_rate) * loss)


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


def test_pinned_vector():
    p = plan(10_000.0, 1.0, 100.0, 95.0, 110.0)
    expected = dict(risk_amount=100.0, units=20.0, notional=2000.0,
                    reward_risk=2.0, profit=200.0, loss=100.0,
                    breakeven_win_rate=1 / 3, expectancy=50.0)
    for k, v in expected.items():
        assert close(p[k], v), (k, p[k], v)


def test_r_multiple():
    assert close(r_multiple(100.0, 95.0, 110.0), 2.0)
    assert close(r_multiple(100.0, 105.0, 90.0), -2.0)  # short side: price falls
    assert close(r_multiple(100.0, 100.0, 110.0), 0.0)  # zero risk


def test_short_side_and_stop_above_entry():
    p = plan(5_000.0, 2.0, 100.0, 104.0, 90.0)
    assert close(p["units"], 100.0 / 4.0)
    assert close(p["reward_risk"], 10.0 / 4.0)
    assert close(p["loss"], 100.0)


def test_zero_and_negative_inputs():
    for case in (
        (0.0, 1.0, 100.0, 95.0, 110.0),
        (10_000.0, 0.0, 100.0, 95.0, 110.0),
        (10_000.0, -1.0, 100.0, 95.0, 110.0),
        (10_000.0, 1.0, 100.0, 100.0, 110.0),
    ):
        p = plan(*case)
        assert p["units"] == 0.0
        assert p["risk_amount"] == 0.0 or case[3] == case[2]


def test_target_equals_entry():
    p = plan(10_000.0, 1.0, 100.0, 95.0, 100.0)
    assert close(p["reward_risk"], 0.0)
    assert close(p["breakeven_win_rate"], 0.0)
    assert close(p["expectancy"], -50.0)


def test_expectancy_sign():
    # R:R 2, win rate 0.5 -> positive; win rate 0.1 -> negative.
    assert plan(10_000.0, 1.0, 100.0, 95.0, 110.0, 0.5)["expectancy"] > 0
    assert plan(10_000.0, 1.0, 100.0, 95.0, 110.0, 0.1)["expectancy"] < 0
    # At the break-even win rate, expectancy is (near) zero.
    p = plan(10_000.0, 1.0, 100.0, 95.0, 110.0, 1 / 3)
    assert abs(p["expectancy"]) < 1e-9


def test_randomized_against_oracle():
    rng = random.Random(3016)
    checked = 0
    for _ in range(2000):
        equity = rng.uniform(100.0, 1_000_000.0)
        risk_pct = rng.uniform(0.1, 5.0)
        entry = rng.uniform(1.0, 50_000.0)
        stop = entry * (1 + rng.uniform(-0.2, 0.2))
        target = entry * (1 + rng.uniform(-0.2, 0.3))
        win_rate = rng.uniform(0.0, 1.0)
        got = plan(equity, risk_pct, entry, stop, target, win_rate)
        want = oracle(equity, risk_pct, entry, stop, target, win_rate)
        for k, v in want.items():
            assert close(got[k], v), (k, got[k], v)
        checked += 1
    assert checked == 2000


def test_simulate_is_deterministic():
    a = simulate(2_000, seed=42)
    b = simulate(2_000, seed=42)
    assert a == b
    assert a[0] > 0 and a[1] > 0


def test_lateralus_parity():
    """Run the .ltl port and compare its numeric output to the Python reference."""
    root = Path(__file__).resolve().parents[2]
    ltl = root / "examples" / "trading_risk" / "trading_risk.ltl"
    exe = root / ".venv" / "bin" / "python"
    python = str(exe) if exe.exists() else sys.executable
    out = subprocess.check_output([python, "-m", "lateralus_lang", "run", str(ltl)],
                                  cwd=root, text=True).split()
    assert len(out) == 11, out
    vals = [float(x) for x in out]
    p = plan(10_000.0, 1.0, 100.0, 95.0, 110.0, 0.5)
    expected = [p["risk_amount"], p["units"], p["notional"], p["reward_risk"],
                p["profit"], p["loss"], p["breakeven_win_rate"], p["expectancy"],
                r_multiple(100.0, 95.0, 110.0)]
    for got, want in zip(vals[:9], expected):
        assert close(got, want), (got, want)
    units, profit = simulate(200_000, seed=42)
    assert close(vals[9], units), (vals[9], units)
    assert close(vals[10], profit), (vals[10], profit)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"OK: {len(fns)} tests passed")
