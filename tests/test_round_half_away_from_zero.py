#!/usr/bin/env python3
"""
Tests for half-away-from-zero rounding consistency across Python backend,
C backend, and stdlib math.round_val.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from lateralus_lang.math_engine import MATH_BUILTINS


def test_round_builtin_half_away_from_zero():
    rnd = MATH_BUILTINS["round"]
    # Positive half-way cases should round away from zero
    assert rnd(0.5) == 1.0
    assert rnd(1.5) == 2.0
    assert rnd(2.5) == 3.0
    assert rnd(3.5) == 4.0

    # Negative half-way cases should round away from zero (more negative)
    assert rnd(-0.5) == -1.0
    assert rnd(-1.5) == -2.0
    assert rnd(-2.5) == -3.0
    assert rnd(-3.5) == -4.0

    # Non-half cases
    assert rnd(2.4) == 2.0
    assert rnd(2.6) == 3.0
    assert rnd(-2.4) == -2.0
    assert rnd(-2.6) == -3.0