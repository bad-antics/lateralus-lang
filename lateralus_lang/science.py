import math

def normal_pdf(x: float, mu: float = 0.0, sigma: float = 1.0) -> float:
    """Compute the probability density function of the normal distribution."""
    if sigma <= 0.0:
        raise ValueError("sigma must be positive")
    
    # Check if x - mu overflows even though inputs and sigma are finite
    if math.isfinite(x) and math.isfinite(mu) and math.isfinite(sigma):
        diff = x - mu
        if not math.isfinite(diff):
            # Fallback to avoid premature overflow: (x / sigma) - (mu / sigma)
            z = (x / sigma) - (mu / sigma)
        else:
            z = diff / sigma
    else:
        z = (x - mu) / sigma

    coef = 1.0 / (sigma * math.sqrt(2.0 * math.pi))
    return coef * math.exp(-0.5 * z * z)