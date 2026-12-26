"""Subtitle OCR coverage check - Python reference implementation.

Measures how much subtitle time an OCR pipeline missed when it split,
merged or duplicated detections.

Algorithm:
1. For each reference cue [start, end):
   - Find all detections that overlap with the cue
   - Clip detections to the cue boundaries
   - Merge overlapping detections
   - Calculate gap = cue_duration - merged_coverage
2. Report statistics:
   - fully_missed: cues with gap == duration (no coverage)
   - partially_missed: cues with partial coverage
   - total_uncovered_ms: sum of all gaps
   - worst_gap: (total_gap, index) for the cue with largest gap
"""


def merge_intervals(intervals):
    """Merge overlapping intervals.
    
    Args:
        intervals: List of (start, end) tuples where start < end
        
    Returns:
        List of merged (start, end) tuples, sorted by start time
    """
    if not intervals:
        return []
    
    # Sort by start time
    sorted_intervals = sorted(intervals, key=lambda x: x[0])
    merged = [sorted_intervals[0]]
    
    for start, end in sorted_intervals[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            # Overlapping or adjacent, merge
            merged[-1] = (last_start, max(last_end, end))
        else:
            # No overlap, add new interval
            merged.append((start, end))
    
    return merged


def coverage_check(ref_cues, detections):
    """Check OCR coverage for reference cues.
    
    Args:
        ref_cues: List of (start_ms, end_ms) reference intervals
        detections: List of (start_ms, end_ms) detection intervals
        
    Returns:
        dict with:
            fully_missed: int - cues with no coverage
            partially_missed: int - cues with partial coverage
            total_uncovered_ms: int - total gap time
            worst_gap: (int, int) - (gap_ms, cue_index) for largest gap
    """
    fully_missed = 0
    partially_missed = 0
    total_uncovered_ms = 0
    worst_gap = (0, -1)
    
    # Sort both reference cues and detections by start time
    sorted_cues = sorted(enumerate(ref_cues), key=lambda x: x[1][0])
    sorted_detections = sorted(detections, key=lambda x: x[0])
    
    # Use two-pointer approach for efficiency
    det_idx = 0
    
    for orig_idx, (ref_start, ref_end) in sorted_cues:
        ref_duration = ref_end - ref_start
        
        if ref_duration <= 0:
            continue
        
        # Find detections that overlap with this cue
        # A detection [d_start, d_end) overlaps [ref_start, ref_end) if
        # d_start < ref_end and d_end > ref_start
        overlapping = []
        
        # Skip detections that end before this cue starts
        while det_idx < len(sorted_detections) and sorted_detections[det_idx][1] <= ref_start:
            det_idx += 1
        
        # Collect overlapping detections
        temp_idx = det_idx
        while temp_idx < len(sorted_detections):
            d_start, d_end = sorted_detections[temp_idx]
            
            if d_start >= ref_end:
                # Detection starts after cue ends, no more overlaps
                break
            
            if d_end > ref_start:
                # Detection overlaps with cue, clip to cue boundaries
                clip_start = max(d_start, ref_start)
                clip_end = min(d_end, ref_end)
                if clip_start < clip_end:
                    overlapping.append((clip_start, clip_end))
            
            temp_idx += 1
        
        # Merge overlapping detections
        merged = merge_intervals(overlapping)
        
        # Calculate coverage
        coverage = sum(end - start for start, end in merged)
        gap = ref_duration - coverage
        
        # Update statistics
        if gap == ref_duration:
            fully_missed += 1
        elif gap > 0:
            partially_missed += 1
        
        total_uncovered_ms += gap
        
        if gap > worst_gap[0]:
            worst_gap = (gap, orig_idx)
    
    return {
        "fully_missed": fully_missed,
        "partially_missed": partially_missed,
        "total_uncovered_ms": total_uncovered_ms,
        "worst_gap": worst_gap,
    }


def generate_fixture(seed=42):
    """Generate synthetic fixture for benchmarking.
    
    Creates 100,000 reference cues and ~150,000 detections with realistic
    patterns including splits, merges, and duplicates.
    
    Args:
        seed: Random seed for reproducibility
        
    Returns:
        (ref_cues, detections) tuple
    """
    import random
    random.seed(seed)
    
    ref_cues = []
    detections = []
    
    # Generate 100,000 reference cues
    # Typical subtitle duration: 1000-5000 ms
    # Gap between cues: 0-2000 ms
    current_time = 0
    for _ in range(100000):
        duration = random.randint(1000, 5000)
        ref_cues.append((current_time, current_time + duration))
        current_time += duration + random.randint(0, 2000)
    
    # Generate ~150,000 detections with various patterns
    for ref_start, ref_end in ref_cues:
        ref_duration = ref_end - ref_start
        pattern = random.random()
        
        if pattern < 0.08:
            # Fully missed (no detections)
            pass
        elif pattern < 0.20:
            # Partially missed - single detection with gap
            det_start = ref_start + random.randint(0, ref_duration // 2)
            det_end = det_start + random.randint(ref_duration // 4, ref_duration // 2)
            detections.append((det_start, min(det_end, ref_end)))
        elif pattern < 0.35:
            # Split detection - two non-overlapping detections
            split_point = ref_start + ref_duration // 2
            gap = random.randint(50, 300)
            det1_end = split_point - gap // 2
            det2_start = split_point + gap // 2
            detections.append((ref_start, det1_end))
            detections.append((det2_start, ref_end))
        elif pattern < 0.45:
            # Duplicate detections - overlapping
            det_start = ref_start + random.randint(0, ref_duration // 3)
            det_end = det_start + random.randint(ref_duration // 2, ref_duration)
            detections.append((det_start, min(det_end, ref_end)))
            # Add duplicate with slight offset
            offset = random.randint(-100, 100)
            detections.append((det_start + offset, min(det_end + offset, ref_end)))
        else:
            # Good coverage - single detection covering most of cue
            det_start = ref_start + random.randint(0, 100)
            det_end = ref_end - random.randint(0, 100)
            detections.append((det_start, det_end))
    
    return ref_cues, detections


if __name__ == "__main__":
    import sys
    
    # Run on synthetic fixture
    print("Generating fixture...")
    ref_cues, detections = generate_fixture()
    
    print(f"Reference cues: {len(ref_cues)}")
    print(f"Detections: {len(detections)}")
    
    print("Running coverage check...")
    result = coverage_check(ref_cues, detections)
    
    print(f"Fully missed: {result['fully_missed']}")
    print(f"Partially missed: {result['partially_missed']}")
    print(f"Total uncovered: {result['total_uncovered_ms']} ms")
    print(f"Worst gap: {result['worst_gap'][0]} ms at cue index {result['worst_gap'][1]}")
