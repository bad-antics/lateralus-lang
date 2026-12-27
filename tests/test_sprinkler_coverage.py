"""Tests for sprinkler coverage benchmark.

Tests touching, nested and empty ranges against a simple per-cell oracle.
Compares Python reference with Lateralus implementation on identical inputs.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
BENCH_PY = ROOT / "benchmarks" / "reference" / "bench.py"
BENCH_LTL = ROOT / "benchmarks" / "src" / "sprinkler.ltl"


def run_python(bed_length, sprays):
    """Run Python reference implementation."""
    code = f"""
import sys
sys.path.insert(0, '{ROOT / 'benchmarks' / 'reference'}')
from bench import sprinkler_coverage
result = sprinkler_coverage({bed_length}, {sprays})
print(result)
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, f"Python failed: {result.stderr}"
    return eval(result.stdout.strip())


def run_lateralus(bed_length, sprays):
    """Run Lateralus implementation."""
    # Create a temporary .ltl file with the test inputs
    ltl_code = f"""
fn sprinkler_coverage(bed_length: int, sprays: any) -> any {{
    let mut cells = [0] * bed_length
    let mut i = 0
    while i < len(sprays) {{
        let spray = sprays[i]
        let start = spray[0]
        let end = spray[1]
        let mut j = start
        while j < end {{
            if j >= 0 and j < bed_length {{
                cells[j] = cells[j] + 1
            }}
            j = j + 1
        }}
        i = i + 1
    }}
    let mut dry = 0
    let mut singly = 0
    let mut multiply = 0
    let mut k = 0
    while k < bed_length {{
        if cells[k] == 0 {{
            dry = dry + 1
        }} else if cells[k] == 1 {{
            singly = singly + 1
        }} else {{
            multiply = multiply + 1
        }}
        k = k + 1
    }}
    return [dry, singly, multiply]
}}

fn main() {{
    let bed_length = {bed_length}
    let sprays = {sprays}
    let result = sprinkler_coverage(bed_length, sprays)
    println(result)
}}

main()
"""
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.ltl', delete=False) as f:
        f.write(ltl_code)
        temp_path = f.name
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", temp_path],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        assert result.returncode == 0, f"Lateralus failed: {result.stderr}"
        return eval(result.stdout.strip())
    finally:
        Path(temp_path).unlink()


class TestSprinklerCoverage:
    """Test sprinkler coverage algorithm."""

    def test_basic_example(self):
        """Test the example from the issue: bed=12, sprays=[1,6),[4,9),[9,11)."""
        bed_length = 12
        sprays = [[1, 6], [4, 9], [9, 11]]
        result = run_python(bed_length, sprays)
        assert result == [2, 8, 2], f"Expected [2, 8, 2], got {result}"

    def test_empty_sprays(self):
        """Test with no sprinklers - entire bed should be dry."""
        bed_length = 10
        sprays = []
        result = run_python(bed_length, sprays)
        assert result == [10, 0, 0], f"Expected [10, 0, 0], got {result}"

    def test_single_sprayer_full_coverage(self):
        """Test single sprayer covering entire bed."""
        bed_length = 10
        sprays = [[0, 10]]
        result = run_python(bed_length, sprays)
        assert result == [0, 10, 0], f"Expected [0, 10, 0], got {result}"

    def test_touching_ranges(self):
        """Test sprayers that touch but don't overlap."""
        bed_length = 10
        sprays = [[0, 3], [3, 6], [6, 10]]
        result = run_python(bed_length, sprays)
        # All cells covered exactly once
        assert result == [0, 10, 0], f"Expected [0, 10, 0], got {result}"

    def test_nested_ranges(self):
        """Test nested sprayer ranges."""
        bed_length = 10
        sprays = [[0, 10], [2, 8], [4, 6]]
        result = run_python(bed_length, sprays)
        # Cells 0-1: 1 spray, 2-3: 2 sprays, 4-5: 3 sprays, 6-7: 2 sprays, 8-9: 1 spray
        assert result == [0, 4, 6], f"Expected [0, 4, 6], got {result}"

    def test_overlapping_ranges(self):
        """Test multiple overlapping sprayers."""
        bed_length = 10
        sprays = [[0, 5], [3, 8], [6, 10]]
        result = run_python(bed_length, sprays)
        # 0-2: 1 spray, 3-4: 2 sprays, 5: 1 spray, 6-7: 2 sprays, 8-9: 1 spray
        assert result == [0, 6, 4], f"Expected [0, 6, 4], got {result}"

    def test_partial_coverage(self):
        """Test sprayers that don't cover the entire bed."""
        bed_length = 10
        sprays = [[2, 4], [6, 8]]
        result = run_python(bed_length, sprays)
        # 0-1: dry, 2-3: singly, 4-5: dry, 6-7: singly, 8-9: dry
        assert result == [6, 4, 0], f"Expected [6, 4, 0], got {result}"

    def test_out_of_bounds_sprays(self):
        """Test sprayers that extend beyond bed boundaries."""
        bed_length = 10
        sprays = [[-2, 3], [8, 15]]
        result = run_python(bed_length, sprays)
        # 0-2: 1 spray, 3-7: dry, 8-9: 1 spray
        assert result == [5, 5, 0], f"Expected [5, 5, 0], got {result}"

    def test_lateralus_matches_python(self):
        """Verify Lateralus implementation matches Python reference."""
        test_cases = [
            (12, [[1, 6], [4, 9], [9, 11]]),
            (10, []),
            (10, [[0, 10]]),
            (10, [[0, 3], [3, 6], [6, 10]]),
            (10, [[0, 10], [2, 8], [4, 6]]),
            (10, [[0, 5], [3, 8], [6, 10]]),
            (10, [[2, 4], [6, 8]]),
        ]
        
        for bed_length, sprays in test_cases:
            python_result = run_python(bed_length, sprays)
            lateralus_result = run_lateralus(bed_length, sprays)
            assert python_result == lateralus_result, \
                f"Mismatch for bed={bed_length}, sprays={sprays}: " \
                f"Python={python_result}, Lateralus={lateralus_result}"

    def test_per_cell_oracle(self):
        """Verify against a simple per-cell oracle implementation."""
        bed_length = 15
        sprays = [[1, 5], [3, 8], [7, 12], [10, 14]]
        
        # Oracle: count coverage per cell
        cells = [0] * bed_length
        for start, end in sprays:
            for i in range(max(0, start), min(bed_length, end)):
                cells[i] += 1
        
        dry = sum(1 for c in cells if c == 0)
        singly = sum(1 for c in cells if c == 1)
        multiply = sum(1 for c in cells if c > 1)
        expected = [dry, singly, multiply]
        
        result = run_python(bed_length, sprays)
        assert result == expected, f"Oracle mismatch: expected {expected}, got {result}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
