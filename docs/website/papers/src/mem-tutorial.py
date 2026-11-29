```python
# mem.ltl Alignment Tutorial
# Demonstrates align_up, align_down, and is_aligned with power-of-two alignment

def test_alignment():
    # Power-of-two alignment is required for memory safety and hardware compatibility
    # Example 1: Aligning an address up to the next 16-byte boundary
    addr = 0x1234
    aligned_up = align_up(addr, 16)  # Result: 0x1240
    assert aligned_up == 0x1240, f"align_up failed: {aligned_up}"
    
    # Example 2: Aligning an address down to the previous 8-byte boundary
    addr = 0x5678
    aligned_down = align_down(addr, 8)  # Result: 0x5670
    assert aligned_down == 0x5670, f"align_down failed: {aligned_down}"
    
    # Example 3: Checking if an address is already aligned
    addr = 0x1000
    is_aligned_result = is_aligned(addr, 4096)  # Result: True
    assert is_aligned_result is True, f"is_aligned failed: {is_aligned_result}"
    
    # Edge case: Address already aligned
    addr = 0x2000
    aligned_up_result = align_up(addr, 4096)  # Result: 0x2000
    assert aligned_up_result == 0x2000, f"align_up edge case failed: {aligned_up_result}"
    
    # Edge case: Address between alignment boundaries
    addr = 0x1234
    aligned_down_result = align_down(addr, 16)  # Result: 0x1230
    assert aligned_down_result == 0x1230, f"align_down edge case failed: {aligned_down_result}"

test_alignment()
```

# Alignment Function Overview

## align_up(addr, align)
- Rounds up to the next alignment boundary
- Required for memory allocation in hardware-constrained environments
- Example: align_up(0x1234, 16) → 0x1240

## align_down(addr, align)
- Rounds down to the previous alignment boundary
- Useful for frame alignment in networking protocols
- Example: align_down(0x5678, 8) → 0x5670

## is_aligned(addr, align)
- Checks if an address is already aligned
- Critical for memory safety verification
- Returns True if (addr & (align - 1)) == 0

# Alignment Requirements
- All alignment values must be powers of two (1, 2, 4, 8, 16, ...)
- Misaligned access can cause hardware exceptions on some architectures
- Alignment ensures proper cache line alignment and memory protection