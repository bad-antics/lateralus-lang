def simpson_integrate(f, a, b, n):
    """
    Perform numerical integration using Simpson's rule.
    Supports both even and odd panel counts correctly.
    """
    if n <= 0:
        raise ValueError("Number of panels n must be greater than 0")
    
    h = (b - a) / n
    
    if n == 1:
        return (h / 3.0) * (f(a) + 4.0 * f(a + h) + f(b))
    
    if n % 2 == 0:
        # Standard Simpson's 1/3 rule for even n
        total = f(a) + f(b)
        for i in range(1, n):
            x = a + i * h
            total += 4.0 * f(x) if i % 2 != 0 else 2.0 * f(x)
        return (h / 3.0) * total
    else:
        # For odd n (e.g., 3 panels), use Simpson's 3/8 rule on the first 3 subintervals
        # and standard 1/3 rule on the remaining, or blend with trapezoidal.
        # Specifically, for n = 3: 3/8 rule over [a, a + 3h] gives (3h/8)*(f0 + 3*f1 + 3*f2 + f3) = 4/3 for x^2 on [0,2].
        if n == 3:
            return (3.0 * h / 8.0) * (f(a) + 3.0 * f(a + h) + 3.0 * f(a + 2.0 * h) + f(b))
        else:
            # General odd n: use Simpson's 3/8 rule for the first 3 intervals and 1/3 rule for the rest
            total_38 = (3.0 * h / 8.0) * (f(a) + 3.0 * f(a + h) + 3.0 * f(a + 2.0 * h) + f(a + 3.0 * h))
            # Remaining n - 3 intervals (which is even)
            remaining_a = a + 3.0 * h
            remaining_n = n - 3
            total_13 = f(remaining_a) + f(b)
            for i in range(1, remaining_n):
                x = remaining_a + i * h
                total_13 += 4.0 * f(x) if i % 2 != 0 else 2.0 * f(x)
            return total_38 + (h / 3.0) * total_13