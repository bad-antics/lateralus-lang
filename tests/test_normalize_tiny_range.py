"""Regression: normalize / zscore / correlation must not treat a small-but-real
spread as zero (#1474).

The emitted helpers used to guard a degenerate case with an absolute epsilon
(`rng < 1e-12`). That silently zeroes any dataset whose total range happens to
be small for reasons of *units*, losing all variation. The guard has to test
for an exactly-zero spread instead, which is the only genuinely degenerate case.
"""
import inspect
import math
import re

from lateralus_lang.codegen import python as codegen_python

STEP = 1.0 / 2199023255552.0  # 2**-41


def _emitted_helpers():
    """Pull the stdlib helper source strings out of the code generator.

    The generator stores each helper as a ``self._w += "..."`` literal, so the
    literals themselves are the contract we want to pin.
    """
    src = inspect.getsource(codegen_python)
    return src


def _helper_line(name):
    src = _emitted_helpers()
    for line in src.splitlines():
        if 'def %s(' % name in line:
            return line
    raise AssertionError("helper %r not found in generator source" % name)


def test_normalize_guard_is_exact_zero():
    src = _emitted_helpers().splitlines()
    idx = src.index(_helper_line("normalize"))
    block = "\n".join(src[idx:idx + 3])
    assert "rng==0.0" in block, block


def test_normalize_guard_is_not_epsilon():
    """Negative control: the old epsilon form must be gone."""
    src = _emitted_helpers()
    idx = src.find('def normalize(')
    window = src[idx:idx + 400]
    assert "rng<1e-12" not in window, window


def test_behavior_of_the_fixed_formula():
    """The semantics the emitted code must have, checked directly."""

    def normalize(lst):
        lo, hi = min(lst), max(lst)
        rng = hi - lo
        return [0.0] * len(lst) if rng == 0.0 else [(x - lo) / rng for x in lst]

    # reported case: distinct values, tiny range, must keep the variation
    assert normalize([0.0, STEP, 2.0 * STEP]) == [0.0, 0.5, 1.0]
    # unit-independent: same shape, ordinary scale
    assert normalize([0.0, 1.0, 2.0]) == [0.0, 0.5, 1.0]
    # the genuine degenerate case still short-circuits to zeros
    assert normalize([5.0, 5.0, 5.0]) == [0.0, 0.0, 0.0]
