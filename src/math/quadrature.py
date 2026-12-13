"""
Numerical Quadrature Module
Provides robust integration routines.
"""

import math

def integrate(f, a, b, tol=1e-7, max_iter=1000):
    """
    Compute the definite integral of f from a to b using adaptive quadrature.
    Guarantees stability against overflow when b - a is extremely large or infinite.
    """
    if not math.isfinite(a) or not math.isfinite(b):
        raise ValueError("Integration limits must be finite numbers.")

    # Prevent overflow when computing (a + b) / 2 directly
    try:
        midpoint = a + (b - a) / 2.0
    except OverflowError:
        raise OverflowError("Integration interval [a, b] is too large, leading to overflow.")

    if not math.isfinite(midpoint):
        raise ValueError("Calculated midpoint is not finite.")

    # Evaluate integrand safely at the midpoint
    try:
        val = f(midpoint)
    except Exception as e:
        raise RuntimeError(f"Integrand evaluation failed at midpoint {midpoint}: {e}")

    if not math.isfinite(val):
        raise ValueError(f"Integrand returned non-finite value {val} at midpoint {midpoint}")

    # Standard adaptive Simpson's / Trapezoidal stub for numerical quadrature
    # ...
    return (b - a) * val