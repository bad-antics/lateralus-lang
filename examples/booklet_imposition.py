#!/usr/bin/env python3
"""Saddle-stitched booklet imposition reference script.

Calculates the exact layout of pages for a duplex-printed booklet,
adding blank pages as necessary to ensure the total page count is a multiple of 4.
"""

import sys


def compute_booklet_imposition(num_pages: int) -> list[tuple[int | None, int | None, int | None, int | None]]:
    """Compute sheet imposition for saddle-stitched booklets.

    Returns a list of sheets, where each sheet is a tuple representing:
    (front_left, front_right, back_left, back_right).
    Page numbers are 1-indexed. None represents a blank page.
    """
    if num_pages <= 0:
        return []

    # Round up to the nearest multiple of 4
    remainder = num_pages % 4
    total_pages = num_pages if remainder == 0 else num_pages + (4 - remainder)

    pages = list(range(1, num_pages + 1)) + [None] * (total_pages - num_pages)

    sheets = []
    num_sheets = total_pages // 4

    for i in range(num_sheets):
        front_left = pages[total_pages - 1 - (2 * i)]
        front_right = pages[2 * i]
        back_left = pages[(2 * i) + 1]
        back_right = pages[total_pages - 2 - (2 * i)]
        sheets.append((front_left, front_right, back_left, back_right))

    return sheets


def main() -> None:
    test_cases = [1, 4, 5, 8]
    for n in test_cases:
        print(f"=== Booklet Imposition for {n} input page(s) ===")
        sheets = compute_booklet_imposition(n)
        for idx, sheet in enumerate(sheets, start=1):
            fl, fr, bl, br = sheet
            print(f"  Sheet {idx}: Front [{fl} | {fr}], Back [{bl} | {br}]")
        print()


if __name__ == "__main__":
    main()