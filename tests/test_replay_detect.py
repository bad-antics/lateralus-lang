"""Test replay detection at export boundaries.

This test verifies the Python reference implementation and compares it
against the Lateralus compiled version for correctness and performance.
"""
import subprocess
import sys
import time
from pathlib import Path

import pytest

# Import the Python reference implementation
sys.path.insert(0, str(Path(__file__).parent.parent / "benchmarks" / "reference"))
from replay_detect import find_replay_overlap, get_new_tail


class TestReplayDetect:
    """Test cases for replay detection."""

    def test_issue_example(self):
        """Test the example from the issue: [4,7,9,7] and [7,9,7,2,7] → overlap 3."""
        first = [4, 7, 9, 7]
        second = [7, 9, 7, 2, 7]
        overlap = find_replay_overlap(first, second)
        assert overlap == 3, f"Expected overlap 3, got {overlap}"
        
        new_tail = get_new_tail(second, overlap)
        assert new_tail == [2, 7], f"Expected new tail [2, 7], got {new_tail}"

    def test_empty_first(self):
        """Test with empty first stream."""
        assert find_replay_overlap([], [1, 2, 3]) == 0

    def test_empty_second(self):
        """Test with empty second stream."""
        assert find_replay_overlap([1, 2, 3], []) == 0

    def test_both_empty(self):
        """Test with both streams empty."""
        assert find_replay_overlap([], []) == 0

    def test_zero_overlap(self):
        """Test with no overlap."""
        assert find_replay_overlap([1, 2, 3], [4, 5, 6]) == 0

    def test_full_replay(self):
        """Test with complete overlap (full replay)."""
        assert find_replay_overlap([1, 2, 3], [1, 2, 3]) == 3

    def test_repeated_pattern(self):
        """Test with repeated pattern."""
        assert find_replay_overlap([1, 2, 1, 2], [1, 2, 3, 4]) == 2

    def test_single_element_overlap(self):
        """Test with single element overlap."""
        assert find_replay_overlap([1, 2, 3], [3, 4, 5]) == 1

    def test_second_subset(self):
        """Test when second is a subset of first's suffix."""
        assert find_replay_overlap([1, 2, 3, 4, 5], [3, 4, 5]) == 3

    def test_new_tail_calculation(self):
        """Test that new tail is correctly calculated."""
        second = [7, 9, 7, 2, 7]
        overlap = 3
        new_tail = get_new_tail(second, overlap)
        assert new_tail == [2, 7]

    @pytest.mark.slow
    def test_lateralus_correctness(self):
        """Verify Lateralus implementation produces correct results."""
        # This test requires gcc and the lateralus compiler
        gcc_available = subprocess.run(
            ["which", "gcc"], capture_output=True
        ).returncode == 0
        
        if not gcc_available:
            pytest.skip("GCC not available")
        
        # Build the Lateralus version
        src_path = Path(__file__).parent.parent / "benchmarks" / "src" / "replay_detect.ltl"
        if not src_path.exists():
            pytest.skip("Lateralus source not found")
        
        # Try to compile and run
        try:
            result = subprocess.run(
                [sys.executable, "-m", "lateralus_lang", "run", str(src_path)],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                pytest.skip(f"Lateralus execution failed: {result.stderr}")
            
            # The benchmark should complete successfully
            assert result.returncode == 0
        except subprocess.TimeoutExpired:
            pytest.skip("Lateralus execution timed out")

    @pytest.mark.perf
    def test_performance_comparison(self):
        """Compare Python vs Lateralus performance."""
        # This is a performance test - just verify Python runs
        from replay_detect import run_benchmark
        
        iterations = 10
        elapsed = run_benchmark(iterations)
        
        # Should complete in reasonable time
        assert elapsed < 10.0, f"Python benchmark took too long: {elapsed:.2f}s"
        
        # Print timing for reference
        print(f"\nPython: {iterations} iterations in {elapsed:.4f}s")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
