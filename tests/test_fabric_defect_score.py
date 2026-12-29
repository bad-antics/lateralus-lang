"""
Test fabric defect score calculator - validates Python implementation
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from benchmarks.reference.fabric_defect_score import score_roll, score_roll_brute


class TestFabricDefectScore:
    """Test the fabric defect score calculator"""
    
    def test_basic_scoring(self):
        """Test basic defect scoring with capping"""
        defects = [
            (5, 2), (5, 1), (5, 2),   # metre 5: 2+1+2=5, capped to 4
            (10, 3),
            (50, 1), (50, 1),         # metre 50: 1+1=2
            (120, 4),
            (150, 2), (150, 3)        # metre 150: 2+3=5, capped to 4
        ]
        score, start = score_roll(defects, 100)
        # Window [5, 105): metres 5, 10, 50 → 4+3+2 = 9
        # Window [10, 110): metres 10, 50 → 3+2 = 5
        # Window [21, 121): metres 50, 120 → 2+4 = 6
        # Window [51, 151): metres 120, 150 → 4+4 = 8
        # Best is window starting at 5 with score 9
        assert score == 9
        assert start == 5
    
    def test_empty_defects(self):
        """Test with no defects"""
        score, start = score_roll([], 100)
        assert score == 0
        assert start == 0
    
    def test_gaps(self):
        """Test with large gaps between defects"""
        defects = [(0, 2), (200, 3)]
        score, start = score_roll(defects, 100)
        # Window [0, 100): metre 0 → 2
        # Window [101, 201): metre 200 → 3
        # Best is window starting at 101 with score 3
        assert score == 3
        assert start == 101
    
    def test_ties_earliest_wins(self):
        """Test that ties are broken by earliest start"""
        defects = [(10, 4), (110, 4)]
        score, start = score_roll(defects, 100)
        # Window [10, 110): metre 10 → 4
        # Window [11, 111): nothing → 0
        # Window [110, 210): metre 110 → 4
        # Tie at score 4, earliest start wins
        assert score == 4
        assert start == 10
    
    def test_capping_at_four(self):
        """Test that each metre is capped at 4 points"""
        defects = [(5, 10), (5, 10), (5, 10)]  # metre 5: 30 points, capped to 4
        score, start = score_roll(defects, 100)
        assert score == 4
        assert start == 5
    
    def test_single_defect(self):
        """Test with single defect"""
        defects = [(50, 3)]
        score, start = score_roll(defects, 100)
        assert score == 3
        assert start == 50
    
    def test_window_size(self):
        """Test different window sizes"""
        defects = [(10, 2), (50, 3), (90, 4)]
        
        # Window of 100: all three fit
        score, start = score_roll(defects, 100)
        assert score == 9  # 2+3+4
        assert start == 10
        
        # Window of 50: only two fit at a time
        score, start = score_roll(defects, 50)
        # Window [10, 60): metres 10, 50 → 2+3 = 5
        # Window [40, 90): metres 50 → 3
        # Window [41, 91): metres 50, 90 → 3+4 = 7
        assert score == 7
        assert start == 41
    
    def test_brute_force_consistency(self):
        """Test that optimized version matches brute force"""
        test_cases = [
            [(5, 2), (10, 3), (50, 1)],
            [(0, 4), (100, 4), (200, 4)],
            [(10, 1), (10, 1), (10, 1), (10, 1)],
            [(50, 2)],
            [],
        ]
        
        for defects in test_cases:
            opt_score, opt_start = score_roll(defects, 100)
            brute_score, brute_start = score_roll_brute(defects, 100)
            assert opt_score == brute_score, f"Mismatch for {defects}"
            assert opt_start == brute_start, f"Start mismatch for {defects}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
