import math
import pytest

from lateralus_lang.algorithms import lcm

def test_lcm_zero_zero():
    assert lcm(0, 0) == 0

@pytest.mark.parametrize("a,b", [(a, b) for a in range(-5, 6) for b in range(-5, 6)])
def test_lcm_matches_math(a, b):
    assert lcm(a, b) == math.lcm(a, b)