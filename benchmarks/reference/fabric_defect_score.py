"""
Rolling fabric defect score calculator.

Scores a roll of fabric from defect records sorted by metre.
Each metre is capped at 4 points (Ten Point System variant).
Reports the highest-scoring 100-metre window, choosing earliest start on ties.
"""


def score_roll(defects: list, window: int = 100) -> tuple:
    """
    Calculate the highest-scoring window in a fabric roll.
    
    Args:
        defects: List of (metre, points) tuples, sorted by metre
        window: Window size in metres (default 100)
    
    Returns:
        (best_score, start_metre) tuple
    """
    if not defects:
        return (0, 0)
    
    # Group defects by metre and cap each at 4 points
    metre_scores = {}
    for metre, points in defects:
        if metre not in metre_scores:
            metre_scores[metre] = 0
        metre_scores[metre] = min(metre_scores[metre] + points, 4)
    
    if not metre_scores:
        return (0, 0)
    
    # Get sorted metres
    metres = sorted(metre_scores.keys())
    min_metre = metres[0]
    max_metre = metres[-1]
    
    # Sliding window approach
    best_score = 0
    best_start = min_metre
    
    # Try each possible starting position
    for start in range(min_metre, max_metre + 1):
        end = start + window
        
        # Sum scores in this window
        window_score = 0
        for m in metres:
            if start <= m < end:
                window_score += metre_scores[m]
        
        # Update best (earliest start wins ties)
        if window_score > best_score:
            best_score = window_score
            best_start = start
    
    return (best_score, best_start)


def score_roll_brute(defects: list, window: int = 100) -> tuple:
    """
    Brute-force reference implementation for testing.
    """
    if not defects:
        return (0, 0)
    
    # Group and cap
    metre_scores = {}
    for metre, points in defects:
        if metre not in metre_scores:
            metre_scores[metre] = 0
        metre_scores[metre] = min(metre_scores[metre] + points, 4)
    
    if not metre_scores:
        return (0, 0)
    
    metres = sorted(metre_scores.keys())
    min_metre = metres[0]
    max_metre = metres[-1]
    
    best_score = 0
    best_start = min_metre
    
    for start in range(min_metre, max_metre + 1):
        end = start + window
        window_score = sum(
            metre_scores[m] for m in metres if start <= m < end
        )
        
        if window_score > best_score:
            best_score = window_score
            best_start = start
    
    return (best_score, best_start)


if __name__ == "__main__":
    # Example: defects at various metres with point values
    defects = [
        (5, 2), (5, 1), (5, 2),   # metre 5: 2+1+2=5, capped to 4
        (10, 3),
        (50, 1), (50, 1),         # metre 50: 1+1=2
        (120, 4),
        (150, 2), (150, 3),       # metre 150: 2+3=5, capped to 4
    ]
    
    score, start = score_roll(defects)
    print(f"Best window: score={score}, starts at metre {start}")
    
    # Test with gaps
    defects2 = [(0, 2), (200, 3)]
    score2, start2 = score_roll(defects2, window=100)
    print(f"Gap test: score={score2}, starts at metre {start2}")
    
    # Test with ties (should pick earliest)
    defects3 = [(10, 4), (110, 4)]
    score3, start3 = score_roll(defects3, window=100)
    print(f"Tie test: score={score3}, starts at metre {start3} (should be 10)")
