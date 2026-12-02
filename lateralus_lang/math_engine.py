# -*- coding: utf-8 -*-
"""
Lateralus Python Math Engine - Automatic Differentiation & Dual Numbers.
"""

import math

class Dual:
    """Represents a dual number a + b*epsilon where epsilon^2 = 0."""
    
    def __init__(self, real, dual=0.0):
        self.real = float(real)
        self.dual = float(dual)
        
    def __add__(self, other):
        other = _as_dual(other)
        return Dual(self.real + other.real, self.dual + other.dual)
        
    def __radd__(self, other):
        return self + other
        
    def __sub__(self, other):
        other = _as_dual(other)
        return Dual(self.real - other.real, self.dual - other.dual)
        
    def __rsub__(self, other):
        other = _as_dual(other)
        return Dual(other.real - self.real, other.dual - self.dual)
        
    def __mul__(self, other):
        other = _as_dual(other)
        # (a + b*eps)(c + d*eps) = ac + (ad + bc)*eps
        return Dual(
            self.real * other.real,
            self.real * other.dual + self.dual * other.real
        )
        
    def __rmul__(self, other):
        return self * other
        
    def __truediv__(self, other):
        other = _as_dual(other)
        if other.real == 0.0:
            raise ZeroDivisionError("division by zero")
        # (a + b*eps) / (c + d*eps) = (a/c) + ((b*c - a*d) / c^2)*eps
        real = self.real / other.real
        dual = (self.dual * other.real - self.real * other.dual) / (other.real ** 2)
        return Dual(real, dual)

    def __rtruediv__(self, other):
        other = _as_dual(other)
        return other / self
        
    def __pow__(self, power):
        if isinstance(power, (int, float)):
            # f(x) = x^n -> f'(x) = n * x^(n-1) * x'
            real = self.real ** power
            if self.real == 0.0 and power < 0:
                raise ZeroDivisionError("division by zero in power")
            dual = power * (self.real ** (power - 1)) * self.dual
            return Dual(real, dual)
        raise TypeError("unsupported power type")

    def __neg__(self):
        return Dual(-self.real, -self.dual)

    def __repr__(self):
        return f"Dual({self.real}, {self.dual})"


def _as_dual(val):
    if isinstance(val, Dual):
        return val
    if isinstance(val, (int, float)):
        return Dual(val, 0.0)
    raise TypeError(f"Cannot convert {type(val)} to Dual")


def derivative(f, x):
    """Compute the derivative of function f at scalar point x using dual numbers."""
    d_x = Dual(float(x), 1.0)
    result = f(d_x)
    if isinstance(result, Dual):
        return result.dual
    return 0.0