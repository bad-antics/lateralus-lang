"""
tests/test_sainte_lague.py - Tests for Sainte-Laguë seat allocation
====================================================================
Tests for the Sainte-Laguë method implementation in both Python and Lateralus.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest


class TestSainteLaguePython:
    """Test the Python reference implementation."""

    def test_basic_allocation(self):
        """Test basic seat allocation: 60, 25, 15 votes with 7 seats."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [60, 25, 15]
        seats = 7
        result = sainte_lague(votes, seats)
        
        assert result == [4, 2, 1], f"Expected [4, 2, 1], got {result}"
        assert sum(result) == seats

    def test_equal_votes(self):
        """Test allocation with equal votes."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [100, 100, 100]
        seats = 6
        result = sainte_lague(votes, seats)
        
        assert result == [2, 2, 2], f"Expected [2, 2, 2], got {result}"
        assert sum(result) == seats

    def test_zero_votes(self):
        """Test allocation with zero votes for some parties."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [0, 100, 0]
        seats = 3
        result = sainte_lague(votes, seats)
        
        assert result == [0, 3, 0], f"Expected [0, 3, 0], got {result}"
        assert sum(result) == seats

    def test_single_party(self):
        """Test allocation with a single party."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [1000]
        seats = 5
        result = sainte_lague(votes, seats)
        
        assert result == [5], f"Expected [5], got {result}"
        assert sum(result) == seats

    def test_tie_breaking(self):
        """Test that ties are broken by input order."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        # Two parties with equal votes - first party should get the seat
        votes = [100, 100]
        seats = 1
        result = sainte_lague(votes, seats)
        
        assert result == [1, 0], f"Expected [1, 0], got {result}"
        assert sum(result) == seats

    def test_multiple_seats(self):
        """Test allocation with more seats."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [100, 50, 25]
        seats = 10
        result = sainte_lague(votes, seats)
        
        # Verify total seats allocated
        assert sum(result) == seats
        # Verify proportional distribution (larger parties get more seats)
        assert result[0] >= result[1] >= result[2]

    def test_all_zero_votes(self):
        """Test allocation when all parties have zero votes."""
        from benchmarks.reference.sainte_lague import sainte_lague
        
        votes = [0, 0, 0]
        seats = 3
        result = sainte_lague(votes, seats)
        
        # When all votes are zero, seats should still be allocated
        # First party gets all seats due to tie-breaking
        assert sum(result) == seats


class TestSainteLagueLateralus:
    """Test the Lateralus implementation."""

    def test_lateralus_compiles(self):
        """Test that the Lateralus code compiles successfully."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "sainte_lague.ltl"
        compiler = Compiler()
        
        result = compiler.compile_file(str(ltl_path), target=Target.PYTHON)
        assert result.ok, f"Compilation failed: {[e.message for e in result.errors[:3]]}"

    def test_lateralus_to_c(self):
        """Test that the Lateralus code compiles to C."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "sainte_lague.ltl"
        compiler = Compiler()
        
        result = compiler.compile_file(str(ltl_path), target=Target.C)
        assert result.ok, f"C compilation failed: {[e.message for e in result.errors[:3]]}"
        assert result.c_src is not None
        assert "sainte_lague" in result.c_src


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
