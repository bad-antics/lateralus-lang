"""List fixed-gear combinations and their distinct rear tire contact points."""

from math import gcd


def patches(ring, cog):
    """Count contact points with one lead foot and with either foot."""
    divisor = gcd(ring, cog)
    numerator = ring // divisor
    one = cog // divisor
    # A half crank turn adds new positions only for an odd numerator.
    either = one * (1 + numerator % 2)
    return one, either


def combinations(first_ring, last_ring, first_cog, last_cog, low, high):
    """Yield matches in tooth order. Ratio limits are inclusive hundredths."""
    for ring in range(first_ring, last_ring + 1):
        for cog in range(first_cog, last_cog + 1):
            if low * cog <= 100 * ring <= high * cog:
                one, either = patches(ring, cog)
                yield ring, cog, one, either


def report(first_ring, last_ring, first_cog, last_cog, low, high):
    """Print a CSV table and highlight the first maximum for either foot."""
    if min(first_ring, first_cog) < 1 or low < 0:
        print("Invalid range")
        return
    if first_ring > last_ring or first_cog > last_cog or low > high:
        print("Invalid range")
        return

    print("ring,cog,one_foot,either_foot")
    best = None
    for row in combinations(first_ring, last_ring, first_cog, last_cog, low, high):
        ring, cog, one, either = row
        print(f"{ring},{cog},{one},{either}")
        if best is None or either > best[3]:
            best = row

    if best is None:
        print("# No matching gears")
    else:
        ring, cog, _, either = best
        print(f"# Best either-foot coverage: {ring}/{cog} ({either} spots)")


if __name__ == "__main__":
    report(40, 56, 12, 22, 250, 320)
