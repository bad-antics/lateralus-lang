"""Test the half-drop wallpaper calculator."""
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from benchmarks.reference.wallpaper import cut_wallpaper


def test_simple_case():
    """Test basic wallpaper cutting."""
    result = cut_wallpaper(roll_length=10.0, repeat=4.0, strip_height=3.0, num_strips=4)
    assert result['rolls_used'] == 2
    assert result['alignment_trim'] == 0.0
    assert result['unused_tails'] == 2.0


def test_exact_fit():
    """Test scenario requiring new roll for alignment."""
    result = cut_wallpaper(roll_length=6.0, repeat=4.0, strip_height=3.0, num_strips=2)
    assert result['rolls_used'] == 2
    assert result['alignment_trim'] == 2.0
    assert result['unused_tails'] == 4.0


def test_impossible_cut():
    """Test when strip doesn't fit on a single roll."""
    result = cut_wallpaper(roll_length=5.0, repeat=4.0, strip_height=6.0, num_strips=1)
    assert 'error' in result
    assert 'cannot fit' in result['error']


def test_large_workload():
    """Test larger workload for benchmarking."""
    result = cut_wallpaper(roll_length=100.0, repeat=10.0, strip_height=25.0, num_strips=100)
    assert result['rolls_used'] == 25
    assert result['alignment_trim'] == 0.0
    assert result['unused_tails'] == 0.0


if __name__ == "__main__":
    test_simple_case()
    test_exact_fit()
    test_impossible_cut()
    test_large_workload()
    print("All tests passed!")
