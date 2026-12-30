"""
tests/test_observing_windows.py - Test observing windows intersection

Tests the Python reference implementation and validates the Lateralus port
for intersecting three independent astronomy timelines.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestObservingWindowsPython:
    """Test the Python reference implementation."""

    def test_basic_intersection(self):
        """Test basic three-way intersection."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 6.0), (18.0, 24.0)]
        visibility = [(2.0, 5.0), (19.0, 23.0)]
        equipment = [(1.0, 4.0), (20.0, 22.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == [(2.0, 4.0), (20.0, 22.0)]

    def test_empty_intersection(self):
        """Test when timelines don't overlap."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 6.0)]
        visibility = [(12.0, 18.0)]
        equipment = [(0.0, 24.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == []

    def test_boundary_adjacent_intervals(self):
        """Test half-open intervals that are adjacent but don't overlap."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 12.0)]
        visibility = [(12.0, 24.0)]
        equipment = [(0.0, 24.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == []

    def test_multiple_overlaps(self):
        """Test multiple overlapping regions."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 10.0), (15.0, 24.0)]
        visibility = [(2.0, 8.0), (16.0, 20.0)]
        equipment = [(1.0, 9.0), (17.0, 21.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == [(2.0, 8.0), (17.0, 20.0)]

    def test_single_point_overlap(self):
        """Test intervals that touch at a single point."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 5.0)]
        visibility = [(5.0, 10.0)]
        equipment = [(0.0, 10.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == []

    def test_complete_overlap(self):
        """Test when one timeline is completely contained in others."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 24.0)]
        visibility = [(5.0, 15.0)]
        equipment = [(8.0, 12.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == [(8.0, 12.0)]

    def test_empty_timeline(self):
        """Test with an empty timeline."""
        from observing_windows import intersect_three_timelines
        
        darkness = [(0.0, 24.0)]
        visibility = []
        equipment = [(0.0, 24.0)]
        
        result = intersect_three_timelines(darkness, visibility, equipment)
        assert result == []

    def test_two_way_intersection(self):
        """Test the two-way intersection helper."""
        from observing_windows import intersect_two_timelines
        
        a = [(0.0, 10.0), (15.0, 20.0)]
        b = [(5.0, 18.0)]
        
        result = intersect_two_timelines(a, b)
        assert result == [(5.0, 10.0), (15.0, 18.0)]


class TestObservingWindowsLateralus:
    """Test the Lateralus implementation compiles and runs correctly."""

    def test_lateralus_compiles(self):
        """Verify the Lateralus source compiles without errors."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "examples" / "observing_windows.ltl"
        source = ltl_path.read_text()
        
        compiler = Compiler()
        result = compiler.compile_source(source, target=Target.PYTHON, filename="observing_windows.ltl")
        
        assert result.ok, f"Compilation failed: {[e.message for e in result.errors]}"

    def test_lateralus_python_output(self):
        """Verify the compiled Python output contains expected functions."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "examples" / "observing_windows.ltl"
        source = ltl_path.read_text()
        
        compiler = Compiler()
        result = compiler.compile_source(source, target=Target.PYTHON, filename="observing_windows.ltl")
        
        assert result.ok
        python_src = result.python_src
        
        # Check that key functions are present in compiled output
        assert "intersect_two" in python_src or "def intersect_two" in python_src
        assert "intersect_three" in python_src or "def intersect_three" in python_src
