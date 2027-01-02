"""
tests/test_round_robin.py — Round-robin tournament fixture generator tests

Tests the Python reference implementation and validates that the Lateralus
implementation compiles correctly.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from benchmarks.reference.round_robin import (
    generate_round_robin,
    count_fixtures,
    validate_round_robin,
)

ROOT = pathlib.Path(__file__).parent.parent


class TestRoundRobinBasic:
    """Test basic round-robin generation."""

    def test_4_participants_rounds(self):
        """4 participants should produce 3 rounds."""
        participants = ["A", "B", "C", "D"]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 3

    def test_4_participants_fixtures(self):
        """4 participants should produce 6 fixtures."""
        participants = ["A", "B", "C", "D"]
        rounds = generate_round_robin(participants)
        assert count_fixtures(rounds) == 6

    def test_5_participants_rounds(self):
        """5 participants should produce 5 rounds."""
        participants = ["A", "B", "C", "D", "E"]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 5

    def test_5_participants_fixtures(self):
        """5 participants should produce 10 fixtures."""
        participants = ["A", "B", "C", "D", "E"]
        rounds = generate_round_robin(participants)
        assert count_fixtures(rounds) == 10

    def test_6_participants_rounds(self):
        """6 participants should produce 5 rounds."""
        participants = ["A", "B", "C", "D", "E", "F"]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 5

    def test_6_participants_fixtures(self):
        """6 participants should produce 15 fixtures."""
        participants = ["A", "B", "C", "D", "E", "F"]
        rounds = generate_round_robin(participants)
        assert count_fixtures(rounds) == 15


class TestRoundRobinCorrectness:
    """Test correctness properties of round-robin generation."""

    def test_all_pairs_appear_once_4(self):
        """Every pair should appear exactly once for 4 participants."""
        participants = ["A", "B", "C", "D"]
        rounds = generate_round_robin(participants)
        assert validate_round_robin(participants, rounds)

    def test_all_pairs_appear_once_5(self):
        """Every pair should appear exactly once for 5 participants."""
        participants = ["A", "B", "C", "D", "E"]
        rounds = generate_round_robin(participants)
        assert validate_round_robin(participants, rounds)

    def test_all_pairs_appear_once_6(self):
        """Every pair should appear exactly once for 6 participants."""
        participants = ["A", "B", "C", "D", "E", "F"]
        rounds = generate_round_robin(participants)
        assert validate_round_robin(participants, rounds)

    def test_no_duplicate_in_round_4(self):
        """No participant should appear twice in same round for 4 participants."""
        participants = ["A", "B", "C", "D"]
        rounds = generate_round_robin(participants)
        for round_fixtures in rounds:
            seen = set()
            for p1, p2 in round_fixtures:
                if p1 is not None:
                    assert p1 not in seen
                    seen.add(p1)
                if p2 is not None:
                    assert p2 not in seen
                    seen.add(p2)

    def test_no_duplicate_in_round_5(self):
        """No participant should appear twice in same round for 5 participants."""
        participants = ["A", "B", "C", "D", "E"]
        rounds = generate_round_robin(participants)
        for round_fixtures in rounds:
            seen = set()
            for p1, p2 in round_fixtures:
                if p1 is not None:
                    assert p1 not in seen
                    seen.add(p1)
                if p2 is not None:
                    assert p2 not in seen
                    seen.add(p2)

    def test_bye_distribution_5(self):
        """Each participant should get exactly one BYE for 5 participants."""
        participants = ["A", "B", "C", "D", "E"]
        rounds = generate_round_robin(participants)
        assert validate_round_robin(participants, rounds)

    def test_bye_distribution_7(self):
        """Each participant should get exactly one BYE for 7 participants."""
        participants = ["A", "B", "C", "D", "E", "F", "G"]
        rounds = generate_round_robin(participants)
        assert validate_round_robin(participants, rounds)


class TestRoundRobinEdgeCases:
    """Test edge cases."""

    def test_2_participants(self):
        """2 participants should produce 1 round with 1 fixture."""
        participants = ["A", "B"]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 1
        assert count_fixtures(rounds) == 1
        assert validate_round_robin(participants, rounds)

    def test_3_participants(self):
        """3 participants should produce 3 rounds with 3 fixtures."""
        participants = ["A", "B", "C"]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 3
        assert count_fixtures(rounds) == 3
        assert validate_round_robin(participants, rounds)

    def test_deterministic_output(self):
        """Repeated runs should produce identical output."""
        participants = ["A", "B", "C", "D"]
        rounds1 = generate_round_robin(participants)
        rounds2 = generate_round_robin(participants)
        assert rounds1 == rounds2

    def test_large_participant_count(self):
        """Test with larger participant count."""
        participants = [f"P{i}" for i in range(10)]
        rounds = generate_round_robin(participants)
        assert len(rounds) == 9
        assert count_fixtures(rounds) == 45
        assert validate_round_robin(participants, rounds)


class TestRoundRobinLateralusCompilation:
    """Test that the Lateralus implementation compiles."""

    def test_lateralus_compiles(self):
        """Verify the Lateralus round_robin.ltl compiles without errors."""
        from lateralus_lang.compiler import Compiler, Target

        ltl_path = ROOT / "examples" / "generated" / "round_robin.ltl"
        assert ltl_path.exists(), "round_robin.ltl not found"

        compiler = Compiler()
        result = compiler.compile_file(str(ltl_path), target=Target.PYTHON)
        assert result.ok, f"Compilation failed: {result.errors[0].message if result.errors else 'unknown'}"

    def test_lateralus_compiles_to_c(self):
        """Verify the Lateralus round_robin.ltl compiles to C."""
        from lateralus_lang.compiler import Compiler, Target

        ltl_path = ROOT / "examples" / "generated" / "round_robin.ltl"
        compiler = Compiler()
        result = compiler.compile_file(str(ltl_path), target=Target.C)
        assert result.ok, f"C compilation failed: {result.errors[0].message if result.errors else 'unknown'}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
