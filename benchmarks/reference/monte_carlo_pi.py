"""Monte Carlo estimation of π using xorshift32 PRNG.

This is the Python reference implementation. The Lateralus port must
produce byte-identical output when given the same seed and sample count.
"""
import sys


class Xorshift32:
    """Deterministic xorshift32 PRNG."""

    def __init__(self, seed: int):
        self.state = seed & 0xFFFFFFFF

    def next_u32(self) -> int:
        """Generate next 32-bit unsigned integer."""
        x = self.state
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= (x >> 17) & 0xFFFFFFFF
        x ^= (x << 5) & 0xFFFFFFFF
        self.state = x & 0xFFFFFFFF
        return self.state

    def next_float(self) -> float:
        """Generate uniform float in [0, 1)."""
        return self.next_u32() / 4294967296.0


def monte_carlo_pi(n_samples: int, seed: int = 0x12345678) -> tuple[int, float]:
    """Estimate π using Monte Carlo sampling.

    Args:
        n_samples: Number of random points to generate
        seed: PRNG seed (default: 0x12345678)

    Returns:
        Tuple of (inside_count, pi_estimate)
    """
    rng = Xorshift32(seed)
    inside = 0

    for _ in range(n_samples):
        x = rng.next_float()
        y = rng.next_float()
        if x * x + y * y <= 1.0:
            inside += 1

    pi_estimate = 4.0 * inside / n_samples
    return inside, pi_estimate


def main():
    """Run Monte Carlo π estimation."""
    if len(sys.argv) > 1:
        n_samples = int(sys.argv[1])
    else:
        n_samples = 10_000_000

    inside, pi_estimate = monte_carlo_pi(n_samples)
    print(inside)
    print(f"{pi_estimate:.16f}")


if __name__ == "__main__":
    main()
