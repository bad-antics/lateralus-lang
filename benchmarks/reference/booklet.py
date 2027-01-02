#!/usr/bin/env python3
"""
Saddle-stitched booklet imposition - Python reference implementation.

For a duplex printer, emits front/back page pairs in folding order,
including blank pages when document length is not divisible by four.

Example: For 8 pages, outer sheet is 8|1 on front and 2|7 on back.
"""
from __future__ import annotations
import math
from typing import List, Tuple, Optional


def booklet_impose(num_pages: int) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """
    Compute saddle-stitched booklet imposition for given page count.
    
    Args:
        num_pages: Number of content pages (1-indexed)
    
    Returns:
        List of sheets, where each sheet is ((front_left, front_right), (back_left, back_right))
        Page numbers > num_pages represent blank pages.
    """
    # Pad to next multiple of 4
    total_pages = math.ceil(num_pages / 4) * 4
    num_sheets = total_pages // 4
    
    sheets = []
    for i in range(num_sheets):
        # Sheet i (0-indexed from outside)
        # Front: left = total_pages - 2*i, right = 2*i + 1
        # Back: left = 2*i + 2, right = total_pages - 2*i - 1
        front_left = total_pages - 2 * i
        front_right = 2 * i + 1
        back_left = 2 * i + 2
        back_right = total_pages - 2 * i - 1
        
        sheets.append(((front_left, front_right), (back_left, back_right)))
    
    return sheets


def format_sheet(sheet: Tuple[Tuple[int, int], Tuple[int, int]], num_pages: int) -> str:
    """Format a sheet for display, marking blanks."""
    (fl, fr), (bl, br) = sheet
    
    def page_str(p: int) -> str:
        return str(p) if p <= num_pages else f"{p}(blank)"
    
    return f"Front: {page_str(fl)}|{page_str(fr)}, Back: {page_str(bl)}|{page_str(br)}"


def verify_imposition(num_pages: int) -> bool:
    """Verify that every input page appears exactly once in the imposition."""
    sheets = booklet_impose(num_pages)
    all_pages = []
    
    for (fl, fr), (bl, br) in sheets:
        all_pages.extend([fl, fr, bl, br])
    
    # Check that pages 1..num_pages each appear exactly once
    for page in range(1, num_pages + 1):
        if all_pages.count(page) != 1:
            return False
    
    return True


def main():
    """Demonstrate booklet imposition for various page counts."""
    test_cases = [1, 4, 5, 8]
    
    for num_pages in test_cases:
        print(f"\n=== {num_pages} pages ===")
        sheets = booklet_impose(num_pages)
        
        for i, sheet in enumerate(sheets):
            print(f"Sheet {i + 1}: {format_sheet(sheet, num_pages)}")
        
        # Verify correctness
        if verify_imposition(num_pages):
            print(f"✓ All {num_pages} pages appear exactly once")
        else:
            print(f"✗ ERROR: Page verification failed")


if __name__ == "__main__":
    main()
