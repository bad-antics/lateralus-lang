"""
Lateralus Mathematical Engine.
Provides core mathematical routines and statistical functions.
"""

from typing import List, Union
import math

Number = Union[int, float]

def mean(data: List[Number]) -> float:
    """Calculate the arithmetic mean of a dataset."""
    if not data:
        raise ValueError("Cannot calculate mean of empty dataset")
    return sum(data) / len(data)

def variance(data: List[Number], sample: bool = True) -> float:
    """Calculate the variance of a dataset."""
    n = len(data)
    if n < 2 and sample:
        raise ValueError("Sample variance requires at least 2 data points")
    if n == 0:
        raise ValueError("Cannot calculate variance of empty dataset")
    m = mean(data)
    sum_sq_diff = sum((x - m) ** 2 for x in data)
    denom = (n - 1) if sample else n
    return sum_sq_diff / denom

def std_dev(data: List[Number], sample: bool = True) -> float:
    """Calculate the standard deviation of a dataset."""
    return math.sqrt(variance(data, sample=sample))

def covariance(x: List[Number], y: List[Number], sample: bool = True) -> float:
    """Calculate the covariance between two datasets."""
    if len(x) != len(y):
        raise ValueError("Datasets must have the same length")
    n = len(x)
    if n < 2 and sample:
        raise ValueError("Sample covariance requires at least 2 data points")
    if n == 0:
        raise ValueError("Cannot calculate covariance of empty datasets")
    
    mx = mean(x)
    my = mean(y)
    
    sum_products = sum((x[i] - mx) * (y[i] - my) for i in range(n))
    denom = (n - 1) if sample else n
    return sum_products / denom

def correlation(x: List[Number], y: List[Number]) -> float:
    """Calculate the Pearson correlation coefficient between two datasets."""
    if len(x) != len(y):
        raise ValueError("Datasets must have the same length")
    n = len(x)
    if n < 2:
        raise ValueError("Correlation requires at least 2 data points")
    
    mx = mean(x)
    my = mean(y)
    
    # Rescale inputs or intermediate components to avoid subnormal rounding issues and loss of precision
    x_diffs = [xi - mx for xi in x]
    y_diffs = [yi - my for yi in y]
    
    max_x = max((abs(d) for d in x_diffs), default=0.0)
    max_y = max((abs(d) for d in y_diffs), default=0.0)
    
    if max_x == 0.0 or max_y == 0.0:
        raise ValueError("Standard deviation is zero; correlation is undefined")
        
    x_scaled = [d / max_x for d in x_diffs]
    y_scaled = [d / max_y for d in y_diffs]
    
    sum_xy = sum(xs * ys for xs, ys in zip(x_scaled, y_scaled))
    sum_xx = sum(xs * xs for xs in x_scaled)
    sum_yy = sum(ys * ys for ys in y_scaled)
    
    denom = math.sqrt(sum_xx * sum_yy)
    if denom == 0.0:
        raise ValueError("Standard deviation is zero; correlation is undefined")
        
    r = sum_xy / denom
    
    # Clamp to valid range [-1.0, 1.0] to guard against floating-point inaccuracies
    if r > 1.0:
        if r <= 1.0 + 1e-7:
            return 1.0
        return 1.0
    elif r < -1.0:
        if r >= -1.0 - 1e-7:
            return -1.0
        return -1.0
        
    return r

def dot_product(v1: List[Number], v2: List[Number]) -> Number:
    """Calculate the dot product of two vectors."""
    if len(v1) != len(v2):
        raise ValueError("Vectors must have the same length")
    return sum(a * b for a, b in zip(v1, v2))

def euclidean_distance(v1: List[Number], v2: List[Number]) -> float:
    """Calculate the Euclidean distance between two vectors."""
    if len(v1) != len(v2):
        raise ValueError("Vectors must have the same length")
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))