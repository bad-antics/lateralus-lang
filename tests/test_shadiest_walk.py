"""
Tests for the shadiest_walk algorithm.

Given equal-length street segments with shade percentages, select the k 
consecutive segments with the highest total shade. Break ties by minimizing 
the longest fully exposed stretch, then by earliest start.
"""
import pytest
from lateralus_lang.algorithms import shadiest_walk, _max_exposed_stretch


class TestMaxExposedStretch:
    """Test the helper function for finding max exposed stretch."""
    
    def test_no_exposed_segments(self):
        """All segments have shade > 0."""
        shades = [10, 20, 30, 40, 50]
        assert _max_exposed_stretch(shades, 0, 5) == 0
        assert _max_exposed_stretch(shades, 1, 3) == 0
    
    def test_all_exposed_segments(self):
        """All segments have shade = 0."""
        shades = [0, 0, 0, 0, 0]
        assert _max_exposed_stretch(shades, 0, 5) == 5
        assert _max_exposed_stretch(shades, 1, 3) == 3
    
    def test_single_exposed_segment(self):
        """Single segment with shade = 0."""
        shades = [10, 0, 20, 30]
        assert _max_exposed_stretch(shades, 0, 4) == 1
        assert _max_exposed_stretch(shades, 1, 2) == 1
    
    def test_multiple_exposed_stretches(self):
        """Multiple stretches of exposed segments."""
        shades = [0, 0, 10, 0, 0, 0, 20]
        assert _max_exposed_stretch(shades, 0, 7) == 3
        assert _max_exposed_stretch(shades, 0, 4) == 2
        assert _max_exposed_stretch(shades, 3, 4) == 3
    
    def test_window_subset(self):
        """Test with a window that's a subset of the array."""
        shades = [0, 0, 10, 20, 0, 0]
        assert _max_exposed_stretch(shades, 2, 2) == 0  # [10, 20]
        assert _max_exposed_stretch(shades, 1, 4) == 1  # [0, 10, 20, 0]
        assert _max_exposed_stretch(shades, 0, 3) == 2  # [0, 0, 10]


class TestShadiestWalk:
    """Test the main shadiest_walk algorithm."""
    
    def test_basic_case(self):
        """Simple case with clear maximum."""
        shades = [10, 20, 30, 40, 50]
        assert shadiest_walk(shades, 2) == 3  # 40+50=90
    
    def test_single_segment(self):
        """k=1, just find the maximum."""
        shades = [10, 50, 30, 20]
        assert shadiest_walk(shades, 1) == 1  # 50
    
    def test_entire_array(self):
        """k equals array length."""
        shades = [10, 20, 30]
        assert shadiest_walk(shades, 3) == 0
    
    def test_tie_breaking_by_exposed_stretch(self):
        """Ties broken by minimizing exposed stretch."""
        # Windows: [0,100,0]=100, [100,0,0]=100, [0,0,100]=100, [0,100,0]=100
        # Exposed: [1, 2, 2, 1]. Best exposed=1 at index 0
        shades = [0, 100, 0, 0, 100, 0]
        assert shadiest_walk(shades, 3) == 0
    
    def test_tie_breaking_by_earliest_start(self):
        """Ties broken by earliest start when exposed stretches are equal."""
        # Windows: [50,50]=100, [50,0]=50, [0,0]=0, [0,50]=50, [50,50]=100
        # Best sum=100 at indices 0 and 4. Both have 0 exposed. Earliest=0
        shades = [50, 50, 0, 0, 50, 50]
        assert shadiest_walk(shades, 2) == 0
    
    def test_tie_breaking_combined(self):
        """Test both tie-breaking rules together."""
        # Windows: [0,50,50]=100, [50,50,50]=150, [50,50,0]=100, [50,0,50]=100, [0,50,50]=100, [50,50,50]=150
        # Best sum=150 at indices 1 and 5. Both have 0 exposed. Earliest=1
        shades = [0, 50, 50, 50, 0, 50, 50, 50]
        assert shadiest_walk(shades, 3) == 1
    
    def test_all_zeros(self):
        """All segments have 0 shade."""
        shades = [0, 0, 0, 0, 0]
        # All windows have sum=0 and exposed=k. Earliest start wins.
        assert shadiest_walk(shades, 2) == 0
    
    def test_all_same_shade(self):
        """All segments have the same shade."""
        shades = [50, 50, 50, 50, 50]
        # All windows have same sum and same exposed (0). Earliest wins.
        assert shadiest_walk(shades, 2) == 0
    
    def test_alternating_pattern(self):
        """Alternating shade and exposed segments."""
        shades = [50, 0, 50, 0, 50]
        # All windows of size 2 have sum=50 and exposed=1. Earliest wins.
        assert shadiest_walk(shades, 2) == 0
    
    def test_empty_array(self):
        """Empty array should return -1."""
        assert shadiest_walk([], 2) == -1
    
    def test_k_too_large(self):
        """k larger than array length should return -1."""
        assert shadiest_walk([1, 2], 3) == -1
    
    def test_k_zero(self):
        """k=0 should return -1."""
        assert shadiest_walk([1, 2, 3], 0) == -1
    
    def test_k_negative(self):
        """Negative k should return -1."""
        assert shadiest_walk([1, 2, 3], -1) == -1
    
    def test_complex_scenario(self):
        """Complex scenario with multiple tie-breaking levels."""
        # Create a scenario where we need both tie-breaking rules
        shades = [0, 100, 0, 50, 50, 0, 100, 0]
        # k=2
        # Windows: [0,100]=100, [100,0]=100, [0,50]=50, [50,50]=100, [50,0]=50, [0,100]=100, [100,0]=100
        # Best sum=100 at indices 0, 1, 3, 5, 6
        # Exposed: [1, 1, 0, 1, 1]
        # Best exposed=0 at index 3
        assert shadiest_walk(shades, 2) == 3
    
    def test_large_window(self):
        """Test with larger window size."""
        shades = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        # Best 5 consecutive: [60,70,80,90,100]=400 at index 5
        assert shadiest_walk(shades, 5) == 5
    
    def test_mixed_shade_values(self):
        """Test with various shade percentages."""
        shades = [0, 25, 50, 75, 100, 75, 50, 25, 0]
        # k=3
        # Best should be around the peak at index 4
        # [50,75,100]=225 at 2, [75,100,75]=250 at 3, [100,75,50]=225 at 4
        assert shadiest_walk(shades, 3) == 3


class TestShadiestWalkEdgeCases:
    """Additional edge case tests."""
    
    def test_single_element_array(self):
        """Array with single element."""
        assert shadiest_walk([50], 1) == 0
    
    def test_two_elements_k1(self):
        """Two elements, k=1."""
        assert shadiest_walk([30, 70], 1) == 1
    
    def test_two_elements_k2(self):
        """Two elements, k=2."""
        assert shadiest_walk([30, 70], 2) == 0
    
    def test_all_high_shade(self):
        """All segments have high shade."""
        shades = [80, 90, 85, 95, 88]
        assert shadiest_walk(shades, 2) == 3  # 95+88=183
    
    def test_all_low_shade(self):
        """All segments have low shade."""
        shades = [5, 10, 8, 15, 12]
        assert shadiest_walk(shades, 2) == 3  # 15+12=27
    
    def test_peak_at_start(self):
        """Maximum shade at the start."""
        shades = [100, 90, 10, 20, 30]
        assert shadiest_walk(shades, 2) == 0  # 100+90=190
    
    def test_peak_at_end(self):
        """Maximum shade at the end."""
        shades = [10, 20, 30, 90, 100]
        assert shadiest_walk(shades, 2) == 3  # 90+100=190
    
    def test_peak_in_middle(self):
        """Maximum shade in the middle."""
        shades = [10, 20, 90, 100, 30]
        assert shadiest_walk(shades, 2) == 2  # 90+100=190
