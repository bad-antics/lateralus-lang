#!/usr/bin/env python3
"""
Minimum travel for a freight elevator problem solution.
"""

def min_elevator_travel(floors: list[int]) -> int:
    """
    Calculate the minimum travel distance for a freight elevator to service
    all requested floors, starting from the lowest requested floor or ground
    and visiting all targets efficiently.
    
    For a linear elevator shaft, visiting a set of floors and returning 
    (or stopping at the extremes) typically involves going from the minimum 
    floor to the maximum floor.
    """
    if not floors:
        return 0
    
    unique_floors = sorted(list(set(floors)))
    if len(unique_floors) == 1:
        return 0
        
    # The minimum travel distance to cover all floors from the lowest to the highest
    return unique_floors[-1] - unique_floors[0]


if __name__ == "__main__":
    requested_floors = [4, 1, 7, 3]
    print(f"Floors: {requested_floors}")
    print(f"Minimum travel: {min_elevator_travel(requested_floors)}")