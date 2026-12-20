#!/usr/bin/env python3
"""Fixed-Gear Bicycle Skid Patch Calculator.

Calculates the number of skid patches, gear ratio, and gear inches for a
fixed-gear bicycle given the chainring size, cog size, wheel diameter, and
optional skid foot preference.
"""

from __future__ import annotations

import argparse
import sys
from math import gcd


class SkidPatchCalculator:
    """Calculator for fixed-gear bicycle drivetrain metrics."""

    def __init__(self, chainring: int, cog: int, wheel_diameter_inches: float = 70.0):
        if chainring <= 0 or cog <= 0:
            raise ValueError("Chainring and cog teeth must be positive integers.")
        if wheel_diameter_inches <= 0:
            raise ValueError("Wheel diameter must be a positive number.")

        self.chainring = chainring
        self.cog = cog
        self.wheel_diameter_inches = wheel_diameter_inches

    def gear_ratio(self) -> float:
        """Calculate the gear ratio (chainring / cog)."""
        return self.chainring / self.cog

    def gear_inches(self) -> float:
        """Calculate gear inches based on wheel diameter and gear ratio."""
        return self.gear_ratio() * self.wheel_diameter_inches

    def skid_patches(self) -> int:
        """Calculate the total number of skid patches for the setup.

        The number of skid patches depends on the greatest common divisor (GCD)
        of the chainring and cog teeth, as well as whether the rider ambidextrously
        uses either foot forward.
        """
        g = gcd(self.chainring, self.cog)
        reduced_cog = self.cog // g

        # If reduced cog is even, skid patches = cog / 2 (ambidextrous)
        # If reduced cog is odd, skid patches = cog
        if reduced_cog % 2 == 0:
            return reduced_cog // 2
        return reduced_cog

    def summary(self) -> dict[str, int | float]:
        """Return a summary of all calculated metrics."""
        return {
            "chainring": self.chainring,
            "cog": self.cog,
            "gear_ratio": round(self.gear_ratio(), 2),
            "gear_inches": round(self.gear_inches(), 2),
            "skid_patches": self.skid_patches(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate fixed-gear bicycle skid patches, gear ratio, and gear inches."
    )
    parser.add_argument(
        "-c", "--chainring", type=int, required=True, help="Number of teeth on the chainring"
    )
    parser.add_argument(
        "-g", "--cog", type=int, required=True, help="Number of teeth on the rear cog"
    )
    parser.add_argument(
        "-w",
        "--wheel",
        type=float,
        default=70.0,
        help="Wheel diameter in inches (default: 70.0 for standard 700c with tire)",
    )

    args = parser.parse_args()

    try:
        calc = SkidPatchCalculator(args.chainring, args.cog, args.wheel)
        res = calc.summary()
        print("=== Fixed-Gear Skid Patch Calculator ===")
        print(f"Chainring:      {res['chainring']} teeth")
        print(f"Cog:            {res['cog']} teeth")
        print(f"Gear Ratio:     {res['gear_ratio']}")
        print(f"Gear Inches:    {res['gear_inches']:.2f}″")
        print(f"Skid Patches:   {res['skid_patches']}")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()