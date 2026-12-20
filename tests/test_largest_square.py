"""
tests/test_largest_square.py — Tests for largest all-ones square algorithm

Tests both Python reference and Lateralus implementations.
Verifies correctness against brute force on small cases.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from benchmarks.reference.largest_square import (
    largest_square,
    brute_force_largest_square,
    generate_deterministic_grid,
)


class TestLargestSquarePython:
    """Test Python reference implementation."""

    def test_empty_grid(self):
        assert largest_square([]) == (0, -1, -1)
        assert largest_square([[]]) == (0, -1, -1)

    def test_all_zeros(self):
        grid = [[0, 0], [0, 0]]
        assert largest_square(grid) == (0, -1, -1)

    def test_single_one(self):
        grid = [[0, 0], [0, 1]]
        result = largest_square(grid)
        assert result[0] == 1
        assert result[1] == 1
        assert result[2] == 1

    def test_2x2_all_ones(self):
        grid = [[1, 1], [1, 1]]
        assert largest_square(grid) == (2, 0, 0)

    def test_3x3_all_ones(self):
        grid = [[1, 1, 1], [1, 1, 1], [1, 1, 1]]
        assert largest_square(grid) == (3, 0, 0)

    def test_classic_example(self):
        grid = [
            [1, 0, 1, 0, 0],
            [1, 0, 1, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 0, 0, 1, 0]
        ]
        # Largest 2x2 square has top-left at (1, 2)
        assert largest_square(grid) == (2, 1, 2)

    def test_row_major_tie_breaking(self):
        # Two 2x2 squares: one at (0,0), one at (2,2)
        # Should return the one at (0,0) due to row-major order
        grid = [
            [1, 1, 0, 0],
            [1, 1, 0, 0],
            [0, 0, 1, 1],
            [0, 0, 1, 1]
        ]
        result = largest_square(grid)
        assert result[0] == 2
        assert result[1] == 0
        assert result[2] == 0

    def test_matches_brute_force_small(self):
        """Verify DP matches brute force on small grids."""
        import random
        random.seed(42)
        
        for _ in range(20):
            rows = random.randint(1, 10)
            cols = random.randint(1, 10)
            grid = [[random.randint(0, 1) for _ in range(cols)] for _ in range(rows)]
            
            dp_result = largest_square(grid)
            bf_result = brute_force_largest_square(grid)
            
            assert dp_result == bf_result, f"Mismatch on grid {grid}: DP={dp_result}, BF={bf_result}"

    def test_deterministic_grid_generation(self):
        """Verify grid generation is deterministic."""
        grid1 = generate_deterministic_grid(10, 10, 42)
        grid2 = generate_deterministic_grid(10, 10, 42)
        assert grid1 == grid2

    def test_large_grid_performance(self):
        """Ensure large grids complete in reasonable time."""
        grid = generate_deterministic_grid(500, 500, 42)
        result = largest_square(grid)
        assert result[0] > 0
        assert result[1] >= 0
        assert result[2] >= 0


class TestLargestSquareLateralus:
    """Test Lateralus implementation via C compilation."""

    def test_lateralus_compiles_to_c(self):
        """Verify Lateralus code compiles to C."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "largest_square.ltl"
        if not ltl_path.exists():
            pytest.skip("Lateralus source not found")
        
        src = ltl_path.read_text()
        compiler = Compiler()
        result = compiler.compile_source(src, target=Target.C, filename="largest_square.ltl")
        
        assert result.ok, f"Compilation failed: {[e.message for e in result.errors[:3]]}"
        assert result.c_src is not None
        assert "largest_square" in result.c_src
        assert "min3" in result.c_src

    def test_lateralus_c_code_structure(self):
        """Verify the generated C code has the expected structure."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "largest_square.ltl"
        if not ltl_path.exists():
            pytest.skip("Lateralus source not found")
        
        src = ltl_path.read_text()
        compiler = Compiler()
        result = compiler.compile_source(src, target=Target.C, filename="largest_square.ltl")
        
        assert result.ok, f"Compilation failed: {[e.message for e in result.errors[:3]]}"
        
        c_code = result.c_src
        # Check for key functions
        assert "largest_square" in c_code
        assert "min3" in c_code
        assert "generate_deterministic_grid" in c_code
        assert "main" in c_code


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
