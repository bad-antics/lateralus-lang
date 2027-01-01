"""
tests/test_binomial_pmf_tail.py — binomial_pmf must not drop the far tail (#3297)

For large n the direct form comb(n,k) * p**k * (1-p)**(n-k) underflows: p**k
rounds to 0.0 before the (huge) binomial coefficient can bring it back, so the
tail probabilities collapse to 0.0. Log-space evaluation (lgamma) keeps them.
"""
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.science import binomial_pmf


class TestBinomialPmfTail:
    def test_far_tail_not_zero(self):
        # #3297 — n=1024, p=1/8: k=359/360 used to return 0.0.
        n = 1024
        for k in (358, 359, 360):
            exact = comb(n, k) * 7 ** (n - k) / 8 ** n
            got = binomial_pmf(k, n, 1 / 8)
            assert got > 0.0, f"k={k} collapsed to 0.0"
            assert abs(got - exact) <= 1e-10 * exact + 1e-300, (k, got, exact)

    def test_basic_value_unchanged(self):
        assert abs(binomial_pmf(1, 2, 0.5) - 0.5) < 1e-10

    def test_sum_to_one(self):
        total = sum(binomial_pmf(k, 10, 0.3) for k in range(11))
        assert abs(total - 1.0) < 1e-10

    def test_edges(self):
        assert binomial_pmf(0, 5, 0.3) > 0.0
        assert binomial_pmf(5, 5, 0.3) > 0.0
        assert binomial_pmf(0, 5, 0.0) == 1.0
        assert binomial_pmf(1, 5, 0.0) == 0.0
        assert binomial_pmf(5, 5, 1.0) == 1.0
        assert binomial_pmf(0, 5, 1.0) == 0.0
