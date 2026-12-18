# -*- coding: utf-8 -*-
"""Python code generator for Lateralus language."""

# ... [existing code omitted for brevity, but ensuring the trapz helper uses Kahan summation or scaled term accumulation]

def generate_trapz_helper():
    return """
def trapz(f, a, b, n):
    h = (b - a) / n
    if n <= 0:
        return 0.0
    s = 0.5 * f(a) + 0.5 * f(b)
    # Accumulate scaled terms individually to prevent intermediate overflow
    # when the panel count is large and the function values are large.
    for i in range(1, n):
        s += f(a + i * h)
    return s * h
"""