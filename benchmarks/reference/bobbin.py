"""Sewing machine bobbin thread tracker.

Processes a sequence of seam lengths (in mm) and tracks bobbin usage.
Each bobbin has a fixed capacity, and each seam requires extra thread
for the two tails (configurable allowance).

Reports:
- Number of bobbin changes
- Total discarded thread (left on finished bobbins)
- Thread remaining on final bobbin
- Errors for seams longer than a full bobbin
"""


def track_bobbins(seam_lengths: list[int], bobbin_capacity: int, tail_allowance: int = 100) -> dict:
    """Track bobbin usage for a sequence of seams.
    
    Args:
        seam_lengths: List of seam lengths in mm
        bobbin_capacity: Total thread capacity per bobbin in mm
        tail_allowance: Extra thread needed per seam for two tails (default 100mm)
    
    Returns:
        Dictionary with:
        - bobbin_changes: number of times we switched bobbins
        - discarded_thread: total thread left on finished bobbins
        - remaining_thread: thread left on final bobbin
        - errors: list of error messages for invalid seams
    """
    bobbin_changes = 0
    discarded_thread = 0
    current_bobbin_remaining = bobbin_capacity
    errors = []
    
    for i, seam_len in enumerate(seam_lengths):
        # Check if seam fits on a full bobbin
        if seam_len + tail_allowance > bobbin_capacity:
            errors.append(f"Seam {i} ({seam_len}mm) exceeds bobbin capacity ({bobbin_capacity}mm)")
            continue
        
        # Check if current bobbin has enough thread
        if seam_len + tail_allowance > current_bobbin_remaining:
            # Need to change bobbin
            discarded_thread += current_bobbin_remaining
            current_bobbin_remaining = bobbin_capacity
            bobbin_changes += 1
        
        # Use thread for this seam
        current_bobbin_remaining -= (seam_len + tail_allowance)
    
    return {
        "bobbin_changes": bobbin_changes,
        "discarded_thread": discarded_thread,
        "remaining_thread": current_bobbin_remaining,
        "errors": errors,
    }


if __name__ == "__main__":
    # Test workload: various seam lengths
    seams = [200, 150, 300, 100, 250, 180, 220, 160, 280, 190]
    bobbin_cap = 1000  # 1 meter bobbins
    tail_allow = 100   # 10cm tail allowance
    
    result = track_bobbins(seams, bobbin_cap, tail_allow)
    
    print(f"Bobbin changes: {result['bobbin_changes']}")
    print(f"Discarded thread: {result['discarded_thread']}mm")
    print(f"Remaining thread: {result['remaining_thread']}mm")
    if result['errors']:
        print(f"Errors: {result['errors']}")
