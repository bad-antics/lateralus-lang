"""Tests for subtitle OCR coverage check."""
import pytest
from benchmarks.reference.ocr_coverage import (
    merge_intervals,
    coverage_check,
    generate_fixture,
)


class TestMergeIntervals:
    """Tests for interval merging."""
    
    def test_empty_list(self):
        assert merge_intervals([]) == []
    
    def test_single_interval(self):
        assert merge_intervals([(0, 100)]) == [(0, 100)]
    
    def test_non_overlapping(self):
        intervals = [(0, 100), (200, 300), (400, 500)]
        assert merge_intervals(intervals) == [(0, 100), (200, 300), (400, 500)]
    
    def test_overlapping(self):
        intervals = [(0, 150), (100, 200)]
        assert merge_intervals(intervals) == [(0, 200)]
    
    def test_adjacent(self):
        intervals = [(0, 100), (100, 200)]
        assert merge_intervals(intervals) == [(0, 200)]
    
    def test_contained(self):
        intervals = [(0, 300), (100, 200)]
        assert merge_intervals(intervals) == [(0, 300)]
    
    def test_multiple_overlaps(self):
        intervals = [(0, 100), (50, 150), (120, 200)]
        assert merge_intervals(intervals) == [(0, 200)]
    
    def test_unsorted_input(self):
        intervals = [(200, 300), (0, 100), (50, 150)]
        assert merge_intervals(intervals) == [(0, 150), (200, 300)]
    
    def test_example_from_issue(self):
        """Test the example from the issue description."""
        # Reference: [0, 2000)
        # Detections: [0, 900), [1100, 1700), [1500, 2000)
        # After merging: [0, 900), [1100, 2000)
        # Coverage: 900 + 900 = 1800
        # Gap: 2000 - 1800 = 200
        detections = [(0, 900), (1100, 1700), (1500, 2000)]
        merged = merge_intervals(detections)
        assert merged == [(0, 900), (1100, 2000)]


class TestCoverageCheck:
    """Tests for coverage checking."""
    
    def test_empty_inputs(self):
        result = coverage_check([], [])
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 0
        assert result["total_uncovered_ms"] == 0
        assert result["worst_gap"] == (0, -1)
    
    def test_no_detections(self):
        ref_cues = [(0, 1000), (2000, 3000)]
        result = coverage_check(ref_cues, [])
        assert result["fully_missed"] == 2
        assert result["partially_missed"] == 0
        assert result["total_uncovered_ms"] == 2000
        assert result["worst_gap"] == (1000, 0)
    
    def test_perfect_coverage(self):
        ref_cues = [(0, 1000), (2000, 3000)]
        detections = [(0, 1000), (2000, 3000)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 0
        assert result["total_uncovered_ms"] == 0
    
    def test_partial_coverage(self):
        ref_cues = [(0, 1000)]
        detections = [(0, 500)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 1
        assert result["total_uncovered_ms"] == 500
        assert result["worst_gap"] == (500, 0)
    
    def test_detection_outside_cue(self):
        ref_cues = [(1000, 2000)]
        detections = [(0, 500), (3000, 4000)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 1
        assert result["total_uncovered_ms"] == 1000
    
    def test_detection_clipped_to_cue(self):
        ref_cues = [(1000, 2000)]
        detections = [(500, 2500)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 0
        assert result["total_uncovered_ms"] == 0
    
    def test_split_detection(self):
        """Test the example from the issue."""
        ref_cues = [(0, 2000)]
        detections = [(0, 900), (1100, 1700), (1500, 2000)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 1
        assert result["total_uncovered_ms"] == 200
        assert result["worst_gap"] == (200, 0)
    
    def test_duplicate_detections(self):
        ref_cues = [(0, 1000)]
        detections = [(0, 500), (0, 500), (200, 600)]
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 0
        assert result["partially_missed"] == 1
        assert result["total_uncovered_ms"] == 400
    
    def test_multiple_cues(self):
        ref_cues = [(0, 1000), (2000, 3000), (4000, 5000)]
        detections = [(0, 1000), (2500, 3000)]  # First fully covered, second partial, third missed
        result = coverage_check(ref_cues, detections)
        assert result["fully_missed"] == 1
        assert result["partially_missed"] == 1
        assert result["total_uncovered_ms"] == 1500
        assert result["worst_gap"] == (1000, 2)
    
    def test_worst_gap_tracking(self):
        ref_cues = [(0, 1000), (2000, 3000), (4000, 5000)]
        detections = [(0, 800), (2000, 2200), (4000, 4100)]
        result = coverage_check(ref_cues, detections)
        # Gaps: 200, 800, 900
        assert result["worst_gap"] == (900, 2)


class TestGenerateFixture:
    """Tests for fixture generation."""
    
    def test_fixture_size(self):
        ref_cues, detections = generate_fixture()
        assert len(ref_cues) == 100000
        assert len(detections) > 100000
    
    def test_fixture_reproducibility(self):
        ref_cues1, detections1 = generate_fixture(seed=42)
        ref_cues2, detections2 = generate_fixture(seed=42)
        assert ref_cues1 == ref_cues2
        assert detections1 == detections2
    
    def test_fixture_different_seeds(self):
        ref_cues1, detections1 = generate_fixture(seed=42)
        ref_cues2, detections2 = generate_fixture(seed=123)
        assert ref_cues1 != ref_cues2 or detections1 != detections2
    
    def test_fixture_valid_intervals(self):
        ref_cues, detections = generate_fixture()
        for start, end in ref_cues:
            assert start < end
        for start, end in detections:
            assert start < end


class TestOracleComparison:
    """Compare against per-millisecond oracle for small cases."""
    
    def oracle_coverage(self, ref_cues, detections):
        """Per-millisecond oracle - slow but obviously correct."""
        fully_missed = 0
        partially_missed = 0
        total_uncovered = 0
        worst_gap = (0, -1)
        
        for idx, (ref_start, ref_end) in enumerate(ref_cues):
            # Create per-millisecond coverage array
            covered = [False] * (ref_end - ref_start)
            
            for det_start, det_end in detections:
                # Clip detection to cue boundaries
                clip_start = max(det_start, ref_start)
                clip_end = min(det_end, ref_end)
                
                # Mark covered milliseconds
                for ms in range(clip_start - ref_start, clip_end - ref_start):
                    covered[ms] = True
            
            gap = sum(1 for c in covered if not c)
            duration = len(covered)
            
            if gap == duration:
                fully_missed += 1
            elif gap > 0:
                partially_missed += 1
            
            total_uncovered += gap
            
            if gap > worst_gap[0]:
                worst_gap = (gap, idx)
        
        return {
            "fully_missed": fully_missed,
            "partially_missed": partially_missed,
            "total_uncovered_ms": total_uncovered,
            "worst_gap": worst_gap,
        }
    
    def test_oracle_comparison_small_cases(self):
        """Compare algorithm against oracle on 600 small random cases."""
        import random
        random.seed(12345)
        
        for _ in range(600):
            # Generate small random test case
            num_cues = random.randint(1, 10)
            ref_cues = []
            current_time = 0
            for _ in range(num_cues):
                duration = random.randint(10, 100)
                ref_cues.append((current_time, current_time + duration))
                current_time += duration + random.randint(0, 50)
            
            num_detections = random.randint(0, 20)
            detections = []
            for _ in range(num_detections):
                start = random.randint(0, current_time)
                duration = random.randint(5, 50)
                detections.append((start, start + duration))
            
            # Compare results
            expected = self.oracle_coverage(ref_cues, detections)
            actual = coverage_check(ref_cues, detections)
            
            assert actual == expected, f"Mismatch on ref_cues={ref_cues}, detections={detections}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
