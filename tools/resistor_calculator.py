#!/usr/bin/env python3
"""Optimal Resistor Combination Calculator.

Finds the best series and/or parallel resistor combinations from a standard E-series
to approximate a target resistance value within a given tolerance.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Iterator, List, Sequence, Tuple, Union


# Standard E-series decade multipliers (base values)
E6 = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)
E12 = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)
E24 = (
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1
)
E96 = (
    1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30,
    1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74,
    1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
    2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09,
    3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83, 3.92, 4.02, 4.12,
    4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
    5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32,
    7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76
)


def generate_e_values(series: Sequence[float], min_val: float = 1.0, max_val: float = 10_000_000.0) -> List[float]:
    """Generate resistor values for a given E-series across multiple decades."""
    values = []
    decade = 1.0
    while decade <= max_val:
        for base in series:
            val = base * decade
            if min_val <= val <= max_val:
                values.append(val)
        decade *= 10.0
    return values


@dataclass(frozen=True)
class ResistorCombination:
    resistors: Tuple[float, ...]
    topology: str  # 'series' or 'parallel'
    equivalent_resistance: float
    error_percent: float

    def __str__(self) -> str:
        res_strs = [format_resistance(r) for r in self.resistors]
        top_str = " + ".join(res_strs) if self.topology == "series" else " || ".join(res_strs)
        return (
            f"{top_str} = {format_resistance(self.equivalent_resistance)} "
            f"(Target error: {self.error_percent:+.3f}%)"
        )


def format_resistance(ohms: float) -> str:
    """Format resistance value in a human-readable format (e.g., 4.7kΩ, 220Ω, 1.2MΩ)."""
    if ohms >= 1_000_000:
        return f"{ohms / 1_000_000:.3f}MΩ".rstrip("0").replace(".M", "M")
    elif ohms >= 1_000:
        return f"{ohms / 1_000:.3f}kΩ".rstrip("0").replace(".k", "k")
    else:
        return f"{ohms:.2f}Ω".rstrip("0").rstrip(".")


def calculate_equivalent(resistors: Sequence[float], topology: str) -> float:
    if topology == "series":
        return sum(resistors)
    elif topology == "parallel":
        inv_sum = sum(1.0 / r for r in resistors if r > 0)
        return 1.0 / inv_sum if inv_sum > 0 else float("inf")
    else:
        raise ValueError(f"Unknown topology: {topology}")


def find_optimal_combinations(
    target: float,
    available_resistors: Sequence[float],
    max_resistors: int = 2,
    topology: str = "both",
    tolerance_percent: float = 10.0,
    limit: int = 10
) -> List[ResistorCombination]:
    """Find optimal resistor combinations matching a target resistance."""
    topologies = ["series", "parallel"] if topology == "both" else [topology]
    results: List[ResistorCombination] = []

    # Filter out excessively far resistors to prune search space
    filtered_resistors = [
        r for r in available_resistors
        if (topology == "series" and r <= target * 1.5) or
           (topology == "parallel" and r >= target * 0.5) or
           True  # Keep broad enough for combinations
    ]

    for topo in topologies:
        # Single resistor
        for r in available_resistors:
            eq = calculate_equivalent([r], topo)
            err = ((eq - target) / target) * 100.0
            if abs(err) <= tolerance_percent:
                results.append(ResistorCombination((r,), topo, eq, err))

        if max_resistors >= 2:
            # Combinations up to max_resistors
            # For performance with large sets, we can sample or iterate combinations
            from itertools import combinations_with_replacement
            for combo in combinations_with_replacement(available_resistors, max_resistors):
                eq = calculate_equivalent(combo, topo)
                if math.isinf(eq) or math.isnan(eq):
                    continue
                err = ((eq - target) / target) * 100.0
                if abs(err) <= tolerance_percent:
                    results.append(ResistorCombination(tuple(combo), topo, eq, err))

    # Sort results by absolute error percentage, then by fewer resistors
    results.sort(key=lambda x: (abs(x.error_percent), len(x.resistors)))
    
    # Deduplicate equivalent combinations (e.g. order in series doesn't matter)
    unique_results: List[ResistorCombination] = []
    seen = set()
    for res in results:
        normalized_combo = tuple(sorted(res.resistors)) if res.topology == "series" else res.resistors
        key = (res.topology, normalized_combo)
        if key not in seen:
            seen.add(key)
            unique_results.append(res)

    return unique_results[:limit]


def main() -> None:
    parser = argparse.ArgumentParser(description="Optimal Resistor Combination Calculator")
    parser.add_argument("target", type=float, help="Target resistance in Ohms")
    parser.add_argument(
        "--series",
        choices=["E6", "E12", "E24", "E96"],
        default="E24",
        help="Standard E-series to use (default: E24)"
    )
    parser.add_argument(
        "--max-resistors",
        type=int,
        default=2,
        help="Maximum number of resistors to combine (default: 2)"
    )
    parser.add_argument(
        "--topology",
        choices=["series", "parallel", "both"],
        default="both",
        help="Combination topology (default: both)"
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=10.0,
        help="Maximum acceptable error percentage (default: 10.0)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of results to display (default: 10)"
    )

    args = parser.parse_args()

    series_map = {"E6": E6, "E12": E12, "E24": E24, "E96": E96}
    available = generate_e_values(series_map[args.series], min_val=1.0, max_val=10_000_000.0)

    print(f"Searching for optimal {args.topology} combinations for {format_resistance(args.target)} "
          f"using {args.series} series (max {args.max_resistors} resistors)...")

    combinations = find_optimal_combinations(
        target=args.target,
        available_resistors=available,
        max_resistors=args.max_resistors,
        topology=args.topology,
        tolerance_percent=args.tolerance,
        limit=args.limit
    )

    if not combinations:
        print("No matching resistor combinations found within the specified tolerance.")
        return

    print(f"\nFound {len(combinations)} optimal combinations:")
    for i, combo in enumerate(combinations, 1):
        print(f" {i:2d}. {combo}")


if __name__ == "__main__":
    main()