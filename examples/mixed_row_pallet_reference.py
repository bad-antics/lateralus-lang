#!/usr/bin/env python3
"""Reference solver for the mixed-row pallet loading tutorial.

Rows may use either carton orientation. The search is exact for a single
rectangular pallet because the only decision is how many rows use each
orientation.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Layout:
    cartons: int
    orientation_a_rows: int
    orientation_b_rows: int
    used_depth: int


def best_mixed_layout(
    pallet_width: int, pallet_depth: int, carton_width: int, carton_depth: int
) -> Layout:
    """Return the maximum cartons for two axis-aligned carton orientations."""
    if min(pallet_width, pallet_depth, carton_width, carton_depth) <= 0:
        raise ValueError("all dimensions must be positive")

    across_a, depth_a = pallet_width // carton_width, carton_depth
    across_b, depth_b = pallet_width // carton_depth, carton_width
    best = Layout(0, 0, 0, 0)

    for rows_a in range(pallet_depth // depth_a + 1):
        for rows_b in range(pallet_depth // depth_b + 1):
            used_depth = rows_a * depth_a + rows_b * depth_b
            if used_depth > pallet_depth:
                continue
            cartons = rows_a * across_a + rows_b * across_b
            candidate = Layout(cartons, rows_a, rows_b, used_depth)
            # Prefer more cartons, then less unused depth, then fewer rows.
            key = (candidate.cartons, -candidate.used_depth, -rows_a - rows_b)
            old_key = (best.cartons, -best.used_depth, -best.orientation_a_rows - best.orientation_b_rows)
            if key > old_key:
                best = candidate
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description="solve mixed-row pallet loading")
    parser.add_argument("pallet_width", type=int, nargs="?", default=120)
    parser.add_argument("pallet_depth", type=int, nargs="?", default=100)
    parser.add_argument("carton_width", type=int, nargs="?", default=40)
    parser.add_argument("carton_depth", type=int, nargs="?", default=30)
    args = parser.parse_args()
    print(json.dumps(asdict(best_mixed_layout(args.pallet_width, args.pallet_depth, args.carton_width, args.carton_depth)), sort_keys=True))


if __name__ == "__main__":
    main()
