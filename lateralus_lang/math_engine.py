"""
Lateralus Math Engine - High-precision interval arithmetic and numerical analysis.
"""

import math
from fractions import Fraction

class Interval:
    def __init__(self, lo: float, hi: float):
        if lo > hi:
            raise ValueError(f"Invalid interval bounds: [{lo}, {hi}]")
        self.lo = float(lo)
        self.hi = float(hi)

    @classmethod
    def exact(cls, value: float) -> "Interval":
        return cls(value, value)

    @property
    def mid(self) -> float:
        lo, hi = self.lo, self.hi
        # Compute half-sum robustly to prevent overflow when endpoints are large
        if math.isinf(lo) or math.isinf(hi):
            return (lo + hi) / 2.0
        # If both have the same sign or opposite, check if direct addition might overflow
        # If absolute values are large, halve each operand before adding
        if abs(lo) > 1e307 or abs(hi) > 1e307:
            return (lo / 2.0) + (hi / 2.0)
        return (lo + hi) / 2.0

    @property
    def radius(self) -> float:
        lo, hi = self.lo, self.hi
        if math.isinf(lo) or math.isinf(hi):
            return math.inf
        # Compute half-difference robustly to prevent overflow
        if abs(lo) > 1e307 or abs(hi) > 1e307:
            return (hi / 2.0) - (lo / 2.0)
        return (hi - lo) / 2.0

    def contains(self, x: float) -> bool:
        return self.lo <= x <= self.hi

    def __repr__(self) -> str:
        return f"Interval({self.lo}, {self.hi})"