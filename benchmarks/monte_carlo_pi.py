#!/usr/bin/env python3
"""Monte Carlo estimation of Pi with a deterministic xorshift32 PRNG.

Draws 10,000,000 uniform points in the unit square with a deterministic
xorshift32 PRNG (fixed seed 0x12345678), counts how many fall inside the unit circle,
and prints the inside-count and the Pi estimate.
"""

class Xorshift32:
    def __init__(self, seed: int = 0x12345678):
        self.state = seed & 0xFFFFFFFF

    def next(self) -> int:
        x = self.state
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= (x >> 17) & 0xFFFFFFFF
        x ^= (x << 5) & 0xFFFFFFFF
        self.state = x & 0xFFFFFFFF
        return self.state

    def next_float(self) -> float:
        # Generate a uniform float in [0.0, 1.0)
        return float(self.next()) / 4294967296.0

def run_monte_carlo(samples: int = 10_000_000):
    rng = Xorshift32(0x12345678)
    inside_count = 0

    for _ in range(samples):
        # Scale to [0.0, 1.0]
        x = rng.next_float()
        y = rng.next_float()

        # Check if inside unit circle (x^2 + y^2 <= 1.0)
        if x * x + y * y <= 1.0:
            inside_count += 1

    pi_estimate = 4.0 * float(inside_count) / float(samples)
    return inside_count, pi_estimate

if __name__ == "__main__":
    import sys
    samples = 10_000_000
    if len(sys.argv) > 1:
        samples = int(sys.argv[1])
    
    inside, pi = run_monte_carlo(samples)
    print(f"Samples: {samples}")
    print(f"Inside count: {inside}")
    print(f"Pi estimate: {pi:.6f}")