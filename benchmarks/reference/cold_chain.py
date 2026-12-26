#!/usr/bin/env python3
"""
Cold-chain temperature excursion analysis.

Analyzes temperature logs (sampled once per minute, in tenths of degrees)
to detect excursions above a threshold. Reports:
  - Number of excursion runs
  - Longest excursion run (in minutes)
  - Total excess temperature-time (degree-minutes, in tenths)

This demonstrates measuring both duration and cumulative exposure in one pass.
"""

def analyze_excursions(log: list[int], threshold: int) -> dict:
    """
    Analyze temperature log for excursions above threshold.
    
    Args:
        log: Temperature readings in tenths of a degree (e.g., 80 = 8.0°C)
        threshold: Excursion threshold in tenths of a degree
    
    Returns:
        Dictionary with:
          - runs: number of excursion runs
          - longest: longest run in minutes
          - total_excess: total excess temperature-time in tenths of degree-minutes
    """
    runs = 0
    longest = 0
    current_run = 0
    total_excess = 0
    
    for temp in log:
        if temp > threshold:
            # Above threshold: extend current run
            current_run += 1
            total_excess += (temp - threshold)
        else:
            # At or below threshold: end current run
            if current_run > 0:
                runs += 1
                if current_run > longest:
                    longest = current_run
                current_run = 0
    
    # Handle log ending mid-run
    if current_run > 0:
        runs += 1
        if current_run > longest:
            longest = current_run
    
    return {
        "runs": runs,
        "longest": longest,
        "total_excess": total_excess
    }


def main():
    # Test case 1: Basic excursion pattern
    # Threshold: 80 (8.0°C)
    # Log: [75, 78, 82, 85, 83, 79, 81, 84, 77, 76]
    # Expected: 2 runs, longest=3, total_excess=(2+5+3+0+1+4)=15
    log1 = [75, 78, 82, 85, 83, 79, 81, 84, 77, 76]
    result1 = analyze_excursions(log1, 80)
    print(f"Test 1: runs={result1['runs']}, longest={result1['longest']}, excess={result1['total_excess']}")
    
    # Test case 2: Exact threshold reading (should NOT count as excursion)
    # Log: [79, 80, 81, 80, 79]
    # Expected: 1 run, longest=1, total_excess=1
    log2 = [79, 80, 81, 80, 79]
    result2 = analyze_excursions(log2, 80)
    print(f"Test 2: runs={result2['runs']}, longest={result2['longest']}, excess={result2['total_excess']}")
    
    # Test case 3: Missing sample breaks run (simulated with below-threshold)
    # Log: [82, 83, 75, 84, 85]
    # Expected: 2 runs, longest=2, total_excess=(2+3+4+5)=14
    log3 = [82, 83, 75, 84, 85]
    result3 = analyze_excursions(log3, 80)
    print(f"Test 3: runs={result3['runs']}, longest={result3['longest']}, excess={result3['total_excess']}")
    
    # Test case 4: Log ending mid-run
    # Log: [75, 82, 83, 84]
    # Expected: 1 run, longest=3, total_excess=(2+3+4)=9
    log4 = [75, 82, 83, 84]
    result4 = analyze_excursions(log4, 80)
    print(f"Test 4: runs={result4['runs']}, longest={result4['longest']}, excess={result4['total_excess']}")
    
    # Test case 5: No excursions
    # Log: [75, 76, 77, 78, 79]
    # Expected: 0 runs, longest=0, total_excess=0
    log5 = [75, 76, 77, 78, 79]
    result5 = analyze_excursions(log5, 80)
    print(f"Test 5: runs={result5['runs']}, longest={result5['longest']}, excess={result5['total_excess']}")


if __name__ == "__main__":
    main()
