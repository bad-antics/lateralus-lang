"""
tests/test_booklet_impose.py - Tests for saddle-stitched booklet imposition

Tests the Python reference implementation and verifies correctness for
1, 4, 5, and 8 pages as specified in the issue.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from benchmarks.reference.booklet import (
    booklet_impose,
    format_sheet,
    verify_imposition,
)


class TestBookletImpose:
    """Test saddle-stitched booklet imposition."""

    def test_one_page(self):
        """Test 1 page: should pad to 4 pages, 1 sheet."""
        sheets = booklet_impose(1)
        assert len(sheets) == 1
        # Front: 4|1, Back: 2|3
        assert sheets[0] == ((4, 1), (2, 3))
        assert verify_imposition(1)

    def test_four_pages(self):
        """Test 4 pages: exactly 1 sheet."""
        sheets = booklet_impose(4)
        assert len(sheets) == 1
        # Front: 4|1, Back: 2|3
        assert sheets[0] == ((4, 1), (2, 3))
        assert verify_imposition(4)

    def test_five_pages(self):
        """Test 5 pages: should pad to 8 pages, 2 sheets."""
        sheets = booklet_impose(5)
        assert len(sheets) == 2
        # Sheet 1 (outer): Front: 8|1, Back: 2|7
        assert sheets[0] == ((8, 1), (2, 7))
        # Sheet 2 (inner): Front: 6|3, Back: 4|5
        assert sheets[1] == ((6, 3), (4, 5))
        assert verify_imposition(5)

    def test_eight_pages(self):
        """Test 8 pages: exactly 2 sheets."""
        sheets = booklet_impose(8)
        assert len(sheets) == 2
        # Sheet 1 (outer): Front: 8|1, Back: 2|7
        assert sheets[0] == ((8, 1), (2, 7))
        # Sheet 2 (inner): Front: 6|3, Back: 4|5
        assert sheets[1] == ((6, 3), (4, 5))
        assert verify_imposition(8)

    def test_twelve_pages(self):
        """Test 12 pages: exactly 3 sheets."""
        sheets = booklet_impose(12)
        assert len(sheets) == 3
        # Sheet 1 (outer): Front: 12|1, Back: 2|11
        assert sheets[0] == ((12, 1), (2, 11))
        # Sheet 2 (middle): Front: 10|3, Back: 4|9
        assert sheets[1] == ((10, 3), (4, 9))
        # Sheet 3 (inner): Front: 8|5, Back: 6|7
        assert sheets[2] == ((8, 5), (6, 7))
        assert verify_imposition(12)

    def test_verify_imposition_all_cases(self):
        """Verify that all test cases pass verification."""
        for num_pages in [1, 4, 5, 8, 12, 16, 20]:
            assert verify_imposition(num_pages), f"Verification failed for {num_pages} pages"

    def test_format_sheet_with_blanks(self):
        """Test formatting with blank pages."""
        sheet = ((8, 1), (2, 7))
        formatted = format_sheet(sheet, 5)
        assert "8(blank)" in formatted
        assert "7(blank)" in formatted
        assert "1" in formatted
        assert "2" in formatted

    def test_format_sheet_no_blanks(self):
        """Test formatting without blank pages."""
        sheet = ((8, 1), (2, 7))
        formatted = format_sheet(sheet, 8)
        assert "blank" not in formatted
        assert "8|1" in formatted
        assert "2|7" in formatted

    def test_page_count_divisibility(self):
        """Test that total pages is always divisible by 4."""
        for num_pages in range(1, 21):
            sheets = booklet_impose(num_pages)
            total_positions = len(sheets) * 4
            assert total_positions % 4 == 0
            assert total_positions >= num_pages

    def test_outer_sheet_structure(self):
        """Verify outer sheet has correct structure for 8 pages."""
        sheets = booklet_impose(8)
        outer = sheets[0]
        # Outer sheet front should have last page on left, first on right
        assert outer[0][0] == 8  # front left
        assert outer[0][1] == 1  # front right
        # Outer sheet back should have second page on left, second-to-last on right
        assert outer[1][0] == 2  # back left
        assert outer[1][1] == 7  # back right


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
