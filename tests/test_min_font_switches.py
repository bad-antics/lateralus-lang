"""
Tests for min_font_switches algorithm
"""
import pytest
from lateralus_lang.algorithms import min_font_switches


def test_basic_examples():
    """Test examples from the issue"""
    # [3, 2, 3] -> 0 switches (B/B/B, since 3=both, 2=B)
    assert min_font_switches([3, 2, 3]) == 0
    
    # [1, 3, 2] -> 1 switch (A/A/B or A/B/B)
    assert min_font_switches([1, 3, 2]) == 1


def test_uncovered_position():
    """Test that uncovered positions raise an error"""
    # [1, 0, 2] -> error (position 1 uncovered)
    with pytest.raises(ValueError, match="Uncovered position"):
        min_font_switches([1, 0, 2])


def test_empty_list():
    """Test empty input"""
    assert min_font_switches([]) == 0


def test_single_position():
    """Test single position"""
    assert min_font_switches([1]) == 0
    assert min_font_switches([3]) == 0
    assert min_font_switches([7]) == 0


def test_no_switches_needed():
    """Test cases where no switches are needed"""
    # All positions can use the same face
    assert min_font_switches([1, 1, 1]) == 0
    assert min_font_switches([3, 3, 3]) == 0
    assert min_font_switches([7, 7, 7]) == 0


def test_forced_switches():
    """Test cases where switches are forced"""
    # Alternating faces with no overlap
    assert min_font_switches([1, 2, 1, 2]) == 3
    
    # Can stay on one face when overlap exists
    assert min_font_switches([1, 3, 3, 2]) == 1


def test_three_faces():
    """Test with three different faces"""
    # Masks: 1=A, 2=B, 4=C, 3=A|B, 5=A|C, 6=B|C, 7=A|B|C
    assert min_font_switches([1, 3, 2]) == 1  # A -> A|B -> B
    assert min_font_switches([1, 7, 4]) == 1  # A -> A|B|C -> C
    assert min_font_switches([1, 2, 4]) == 2  # A -> B -> C


def test_long_sequence():
    """Test longer sequences"""
    # All positions can use face A
    assert min_font_switches([1] * 10) == 0
    
    # Alternating with overlap
    assert min_font_switches([1, 3, 2, 3, 1]) == 2


def test_deterministic():
    """Test that the function is deterministic"""
    masks = [3, 2, 3, 1, 7, 4, 5]
    result1 = min_font_switches(masks)
    result2 = min_font_switches(masks)
    assert result1 == result2


def test_brute_force_comparison():
    """Compare DP solution with brute force for small inputs"""
    from itertools import product
    
    def brute_force_min_switches(masks):
        if not masks:
            return 0
        for mask in masks:
            if mask == 0:
                raise ValueError('Uncovered position')
        
        # Find all faces that appear in any mask
        all_faces = set()
        for mask in masks:
            for face in range(32):
                if mask & (1 << face):
                    all_faces.add(face)
        
        if not all_faces:
            return 0
        
        # Try all possible assignments
        min_switches = float('inf')
        for assignment in product(all_faces, repeat=len(masks)):
            # Check if assignment is valid
            valid = True
            for i, face in enumerate(assignment):
                if not (masks[i] & (1 << face)):
                    valid = False
                    break
            if not valid:
                continue
            
            # Count switches
            switches = sum(1 for i in range(1, len(assignment)) if assignment[i] != assignment[i-1])
            min_switches = min(min_switches, switches)
        
        return min_switches
    
    # Test various small inputs
    test_cases = [
        [1],
        [3],
        [1, 2],
        [3, 2, 3],
        [1, 3, 2],
        [1, 1, 1],
        [1, 2, 1, 2],
        [3, 3, 3],
        [1, 3, 3, 2],
        [1, 7, 4],
        [1, 2, 4],
        [3, 2, 3, 1, 7, 4, 5],
    ]
    
    for masks in test_cases:
        dp_result = min_font_switches(masks)
        bf_result = brute_force_min_switches(masks)
        assert dp_result == bf_result, f"Mismatch for {masks}: DP={dp_result}, BF={bf_result}"
