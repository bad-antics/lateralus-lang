# -*- coding: utf-8 -*-
"""
Lateralus Math Engine - Numerical and scientific computing module.
"""

from typing import Callable, Union

# ... [other code in math_engine.py remains unchanged up to the quadrature functions] ...

def trapezoidal_integrate(
    f: Callable[[float], float],
    a: float,
    b: float,
    panels: int = 1000
) -> float:
    """
    Compute the definite integral of f(x) from a to b using the Trapezoidal Rule.
    """
    if panels <= 0:
        raise ValueError("Number of panels must be positive")
    if a == b:
        return 0.0

    width = b - a
    h = width / panels
    
    total = 0.5 * (f(a) + f(b))
    for i in range(1, panels):
        total += f(a + i * h)
        
    return total * width / panels


def simpson_integrate(
    f: Callable[[float], float],
    a: float,
    b: float,
    panels: int = 1000
) -> float:
    """
    Compute the definite integral of f(x) from a to b using Simpson's Rule.
    """
    if panels <= 0:
        raise ValueError("Number of panels must be positive")
    if panels % 2 != 0:
        raise ValueError("Number of panels must be even for Simpson's rule")
    if a == b:
        return 0.0

    width = b - a
    h = width / panels

    total = f(a) + f(b)
    for i in range(1, panels):
        x = a + i * h
        if i % 2 == 0:
            total += 2.0 * f(x)
        else:
            total += 4.0 * f(x)

    return total * (width / panels) / 3.0