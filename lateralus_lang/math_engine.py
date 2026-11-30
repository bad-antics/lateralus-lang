# -*- coding: utf-8 -*-
"""
Lateralus Math Engine - Automatic Differentiation and Mathematical Helpers
"""

import math

class Dual:
    """Dual number for forward-mode automatic differentiation."""
    __slots__ = ('val', 'dot')

    def __init__(self, val, dot=0.0):
        self.val = float(val)
        self.dot = float(dot)

    def __add__(self, other):
        if isinstance(other, Dual):
            return Dual(self.val + other.val, self.dot + other.dot)
        return Dual(self.val + float(other), self.dot)

    def __radd__(self, other):
        return self.__add__(other)

    def __sub__(self, other):
        if isinstance(other, Dual):
            return Dual(self.val - other.val, self.dot - other.dot)
        return Dual(self.val - float(other), self.dot)

    def __rsub__(self, other):
        if isinstance(other, Dual):
            return Dual(other.val - self.val, other.dot - self.dot)
        return Dual(float(other) - self.val, -self.dot)

    def __mul__(self, other):
        if isinstance(other, Dual):
            return Dual(self.val * other.val, self.dot * other.val + self.val * other.dot)
        f = float(other)
        return Dual(self.val * f, self.dot * f)

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, Dual):
            o = other
        else:
            o = Dual(other, 0.0)
        
        # Quotient rule: (u / v)' = (u' * v - u * v') / v^2
        # If the denominator is a constant (o.dot == 0), v' = 0,
        # which simplifies to (u' * v) / v^2 = u' / v.
        # This avoids squaring o.val, which can unnecessarily overflow or underflow
        # even when the final quotient and derivative are perfectly representable.
        if o.dot == 0.0:
            return Dual(self.val / o.val, self.dot / o.val)

        return Dual(
            self.val / o.val,
            (self.dot * o.val - self.val * o.dot) / (o.val * o.val)
        )

    def __rtruediv__(self, other):
        if isinstance(other, Dual):
            u = other
        else:
            u = Dual(other, 0.0)
        return u.__truediv__(self)

    def __neg__(self):
        return Dual(-self.val, -self.dot)

    def __repr__(self):
        return f"Dual(val={self.val}, dot={self.dot})"


def derivative(f, x, h=1e-7):
    """Compute the derivative of function f at point x using forward-mode AD."""
    x_dual = Dual(x, 1.0)
    result = f(x_dual)
    if isinstance(result, Dual):
        return result.dot
    return 0.0