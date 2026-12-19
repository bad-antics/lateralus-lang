# -*- coding: utf-8 -*-
"""
Lateralus Math Engine - Core Mathematical and Statistical Routines
"""

import math
from typing import Tuple, List, Union

def linear_regression(x: List[float], y: List[float]) -> Tuple[float, float]:
    """
    Computes the linear regression (slope, intercept) for two lists of numerical values.
    Raises ValueError if the inputs are empty, unequal in length, or if the x values
    are identical (degenerate dataset where slope is undefined).
    """
    if not x or not y:
        raise ValueError("x and y cannot be empty")
    if len(x) != len(y):
        raise ValueError("x and y must have the same length")
    if len(x) < 2:
        raise ValueError("linear regression requires at least two points")

    # Check for identical x values explicitly to avoid numerical precision gaps
    if all(val == x[0] for val in x) or (max(x) - min(x) == 0.0):
        raise ValueError("all x values are identical — infinite slope")

    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n

    ss_xy = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
    ss_xx = sum((x[i] - mean_x) ** 2 for i in range(n))

    if ss_xx == 0.0 or math.isclose(ss_xx, 0.0, abs_tol=1e-15):
        raise ValueError("all x values are identical — infinite slope")

    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x

    return (slope, intercept)