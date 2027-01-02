"""Half-drop wallpaper cutting calculator.

For a half-drop pattern, every other strip must start half a repeat lower.
This calculator determines how many rolls are needed and where to cut each strip.
"""


def cut_wallpaper(roll_length, repeat, strip_height, num_strips):
    """Calculate wallpaper cuts for half-drop pattern matching.
    
    Args:
        roll_length: length of each roll
        repeat: pattern repeat height
        strip_height: required height for each strip
        num_strips: number of strips to cut
    
    Returns:
        dict with rolls_used, alignment_trim, unused_tails, and roll details
    """
    half_drop = repeat / 2.0
    rolls = []
    current_roll_idx = -1
    current_pos = 0.0
    
    for strip_idx in range(num_strips):
        # Required phase for this strip (alternating 0 and half_drop)
        required_phase = (strip_idx % 2) * half_drop
        
        # Try to cut from current roll
        if current_roll_idx >= 0:
            # Find next position with required phase
            phase_at_current = current_pos % repeat
            if phase_at_current == required_phase:
                cut_pos = current_pos
            elif phase_at_current < required_phase:
                cut_pos = current_pos + (required_phase - phase_at_current)
            else:
                cut_pos = current_pos + (repeat - phase_at_current) + required_phase
            
            # Check if we have enough length
            if cut_pos + strip_height <= roll_length:
                rolls[current_roll_idx]['cuts'].append({
                    'strip': strip_idx,
                    'start': cut_pos,
                    'end': cut_pos + strip_height
                })
                current_pos = cut_pos + strip_height
                continue
        
        # Need a new roll
        current_roll_idx = len(rolls)
        rolls.append({'cuts': []})
        current_pos = required_phase
        
        # Check if strip fits on new roll
        if current_pos + strip_height > roll_length:
            return {'error': f'Strip {strip_idx} cannot fit on a single roll'}
        
        rolls[current_roll_idx]['cuts'].append({
            'strip': strip_idx,
            'start': current_pos,
            'end': current_pos + strip_height
        })
        current_pos = current_pos + strip_height
    
    # Calculate statistics
    alignment_trim = 0.0
    unused_tails = 0.0
    for roll in rolls:
        if roll['cuts']:
            first_cut = roll['cuts'][0]['start']
            alignment_trim += first_cut
            last_cut = roll['cuts'][-1]['end']
            unused_tails += roll_length - last_cut
    
    return {
        'rolls_used': len(rolls),
        'alignment_trim': alignment_trim,
        'unused_tails': unused_tails,
        'rolls': rolls
    }


def run_test_cases():
    """Run hand-worked test cases."""
    # Test case 1: Simple case
    result1 = cut_wallpaper(roll_length=10, repeat=4, strip_height=3, num_strips=4)
    print(f"Test 1: {result1['rolls_used']} rolls, trim={result1['alignment_trim']}, tails={result1['unused_tails']}")
    
    # Test case 2: Exact fit scenario
    result2 = cut_wallpaper(roll_length=6, repeat=4, strip_height=3, num_strips=2)
    print(f"Test 2: {result2['rolls_used']} rolls, trim={result2['alignment_trim']}, tails={result2['unused_tails']}")
    
    # Test case 3: Impossible cut
    result3 = cut_wallpaper(roll_length=5, repeat=4, strip_height=6, num_strips=1)
    print(f"Test 3: {result3}")
    
    # Larger workload for benchmarking
    result4 = cut_wallpaper(roll_length=100, repeat=10, strip_height=25, num_strips=100)
    print(f"Test 4 (large): {result4['rolls_used']} rolls, trim={result4['alignment_trim']:.1f}, tails={result4['unused_tails']:.1f}")


if __name__ == "__main__":
    run_test_cases()
