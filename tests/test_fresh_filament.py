"""
tests/test_fresh_filament.py - Tests for fresh filament calculation

Tests the Python reference implementation for counting fresh filament
advanced across split retractions in 3D printing.
"""
import sys
from pathlib import Path

# Add benchmarks/reference to path
BENCH_REF = Path(__file__).parent.parent / "benchmarks" / "reference"
sys.path.insert(0, str(BENCH_REF))

from bench import fresh_filament, fresh_filament_max_pos, bench_fresh_filament


class TestFreshFilament:
    """Test suite for fresh filament calculation."""

    def test_example_from_issue(self):
        """Test the example from issue #3663: [100, -30, 10, 25, -20] -> (105, 20)"""
        moves = [100, -30, 10, 25, -20]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 105, f"Expected 105 fresh units, got {fresh}"
        assert retracted == 20, f"Expected 20 retracted units, got {retracted}"

    def test_simple_extrusion(self):
        """Test simple forward extrusion without retractions."""
        moves = [10, 20, 30]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 60
        assert retracted == 0

    def test_simple_retraction(self):
        """Test simple retraction without restoration."""
        moves = [100, -30]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 100
        assert retracted == 30

    def test_full_retraction_restoration(self):
        """Test complete retraction and restoration."""
        moves = [100, -50, 50]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 100
        assert retracted == 0

    def test_split_restoration(self):
        """Test restoration spread over multiple moves."""
        moves = [100, -50, 20, 20, 10]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 100
        assert retracted == 0

    def test_multiple_retractions(self):
        """Test multiple retraction cycles."""
        moves = [100, -30, 30, -20, 20]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 100
        assert retracted == 0

    def test_partial_restoration(self):
        """Test partial restoration of retracted filament."""
        moves = [100, -50, 30]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 100  # 100 forward, then 30 used to un-retract (not fresh)
        assert retracted == 20  # 50 - 30 = 20 still retracted

    def test_empty_moves(self):
        """Test empty move list."""
        moves = []
        fresh, retracted = fresh_filament(moves)
        assert fresh == 0
        assert retracted == 0

    def test_only_retractions(self):
        """Test only retraction moves."""
        moves = [-10, -20, -30]
        fresh, retracted = fresh_filament(moves)
        assert fresh == 0
        assert retracted == 60

    def test_max_pos_invariant(self):
        """Test that fresh filament equals maximum cumulative position."""
        test_cases = [
            [100, -30, 10, 25, -20],
            [10, 20, 30],
            [100, -50, 50],
            [100, -50, 20, 20, 10],
            [100, -30, 30, -20, 20],
            [100, -50, 30],
            [-10, -20, -30],
        ]
        for moves in test_cases:
            fresh, _ = fresh_filament(moves)
            max_pos = fresh_filament_max_pos(moves)
            assert fresh == max_pos, f"Mismatch for {moves}: fresh={fresh}, max_pos={max_pos}"

    def test_benchmark_workload(self):
        """Test the benchmark workload produces consistent results."""
        result = bench_fresh_filament()
        # The benchmark should produce a deterministic result
        assert isinstance(result, int)
        assert result > 0

    def test_benchmark_consistency(self):
        """Test that benchmark produces same result on multiple runs."""
        result1 = bench_fresh_filament()
        result2 = bench_fresh_filament()
        assert result1 == result2, "Benchmark should be deterministic"
