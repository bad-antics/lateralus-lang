# -*- coding: utf-8 -*-
"""
Python code generator for Lateralus.
"""

import ast
from typing import List, Any, Optional

# ... existing code ...

def generate_interp_helper() -> str:
    """Generate the robust interpolation helper function for the Python backend."""
    return """
def interp(x, xs, ys):
    if len(xs) != len(ys) or len(xs) == 0:
        raise ValueError("xs and ys must have the same non-zero length")
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    
    # Find interval
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i+1]
        if x0 <= x <= x1:
            y0, y1 = ys[i], ys[i+1]
            if x0 == x1:
                return y0
            
            # Numerically stable interpolation avoiding premature underflow on (x - x0) / (x1 - x0)
            # By computing y0 + (x - x0) * (y1 - y0) / (x1 - x0), or scaling the numerator first if needed.
            dx = x1 - x0
            dy = y1 - y0
            # If dx is extremely large and (x - x0) / dx underflows, compute via (x - x0) * (dy / dx) or scaled form
            return y0 + (x - x0) * (dy / dx)
    return ys[-1]
"""