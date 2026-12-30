"""
Python reference implementation for intersecting observing windows.

Astronomy scheduling program that intersects three independent timelines:
1. Darkness windows (nighttime observing conditions)
2. Target visibility windows (when target is above horizon)
3. Equipment availability windows (when telescope/instruments are free)

Each timeline is a sorted list of non-overlapping half-open intervals [start, end).
Returns the intersection of all three timelines.
"""

from typing import List, Tuple

Interval = Tuple[float, float]
Timeline = List[Interval]


def intersect_two_timelines(a: Timeline, b: Timeline) -> Timeline:
    """Intersect two sorted, non-overlapping timelines."""
    result = []
    i, j = 0, 0
    
    while i < len(a) and j < len(b):
        # Find overlap between a[i] and b[j]
        start = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        
        if start < end:  # Valid overlap
            result.append((start, end))
        
        # Advance the pointer that ends first
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    
    return result


def intersect_three_timelines(
    darkness: Timeline,
    visibility: Timeline,
    equipment: Timeline
) -> Timeline:
    """
    Intersect three independent observing timelines.
    
    Args:
        darkness: Nighttime windows [start, end) in hours
        visibility: Target visibility windows [start, end) in hours
        equipment: Equipment availability windows [start, end) in hours
    
    Returns:
        Sorted list of non-overlapping intervals where all three overlap
    """
    # Intersect darkness and visibility first
    dark_visible = intersect_two_timelines(darkness, visibility)
    
    # Then intersect with equipment availability
    return intersect_two_timelines(dark_visible, equipment)


def main():
    """Example usage with test vectors."""
    # Test case 1: Basic intersection
    darkness = [(0.0, 6.0), (18.0, 24.0)]  # Night: midnight-6am, 6pm-midnight
    visibility = [(2.0, 5.0), (19.0, 23.0)]  # Target visible
    equipment = [(1.0, 4.0), (20.0, 22.0)]  # Telescope available
    
    result = intersect_three_timelines(darkness, visibility, equipment)
    print(f"Test 1 - Basic intersection: {result}")
    # Expected: [(2.0, 4.0), (20.0, 22.0)]
    
    # Test case 2: Empty intersection
    darkness2 = [(0.0, 6.0)]
    visibility2 = [(12.0, 18.0)]  # No overlap with darkness
    equipment2 = [(0.0, 24.0)]
    
    result2 = intersect_three_timelines(darkness2, visibility2, equipment2)
    print(f"Test 2 - Empty intersection: {result2}")
    # Expected: []
    
    # Test case 3: Boundary conditions
    darkness3 = [(0.0, 12.0)]
    visibility3 = [(12.0, 24.0)]  # Adjacent but not overlapping
    equipment3 = [(0.0, 24.0)]
    
    result3 = intersect_three_timelines(darkness3, visibility3, equipment3)
    print(f"Test 3 - Boundary (adjacent intervals): {result3}")
    # Expected: [] (half-open intervals don't overlap at boundary)
    
    # Test case 4: Multiple overlaps
    darkness4 = [(0.0, 10.0), (15.0, 24.0)]
    visibility4 = [(2.0, 8.0), (16.0, 20.0)]
    equipment4 = [(1.0, 9.0), (17.0, 21.0)]
    
    result4 = intersect_three_timelines(darkness4, visibility4, equipment4)
    print(f"Test 4 - Multiple overlaps: {result4}")
    # Expected: [(2.0, 8.0), (17.0, 20.0)]


if __name__ == "__main__":
    main()
