"""
Lateralus Math Engine - Numerical and Symbolic Mathematics
"""

import math

def _numerical_deriv(f, x, h=1e-8):
    """Compute numerical derivative of function f at x using central difference
    with an adaptive step size to handle large inputs gracefully.
    """
    # Use an adaptive step size relative to the magnitude of x to prevent
    # precision loss (ulp collapse) for large inputs.
    eps = 1e-8
    step = max(abs(x), 1.0) * eps
    return (f(x + step) - f(x - step)) / (2.0 * step)

def newton_raphson(f, x0, df=None, tol=1e-7, max_iter=100):
    """Find a root of f(x) using the Newton-Raphson method.
    
    If df (derivative function) is None, a numerical derivative is used.
    """
    x = float(x0)
    for _ in range(max_iter):
        fx = f(x)
        if abs(fx) < tol:
            return x
            
        deriv = df(x) if df is not None else _numerical_deriv(f, x)
        
        if abs(deriv) < 1e-14:
            raise ValueError("Newton-Raphson: derivative too small — no convergence")
            
        x_next = x - fx / deriv
        if abs(x_next - x) < tol:
            return x_next
        x = x_next
        
    raise ValueError("Newton-Raphson: maximum iterations exceeded without convergence")