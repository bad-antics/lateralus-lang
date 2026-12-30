#!/usr/bin/env python3
"""
Bounty #3438: Python port & native Lateralus implementation for intersecting
observing windows across three independent timelines (darkness, target visibility, equipment availability).
"""

import time
from typing import List, Tuple

# Half-open interval: [start, end)
Interval = Tuple[float, float]
Timeline = List[Interval]

def intersect_two(t1: Timeline, t2: Timeline) -> Timeline:
    """Intersects two sorted, non-overlapping timelines of half-open intervals."""
    result: Timeline = []
    i = 0
    j = 0
    while i < len(t1) and j < len(t2):
        start1, end1 = t1[i]
        start2, end2 = t2[j]

        # Find the intersection
        overlap_start = max(start1, start2)
        overlap_end = min(end1, end2)

        if overlap_start < overlap_end:
            result.append((overlap_start, overlap_end))

        # Advance the pointer of the interval that ends earlier
        if end1 < end2:
            i += 1
        else:
            j += 1
    return result

def intersect_timelines(darkness: Timeline, visibility: Timeline, equipment: Timeline) -> Timeline:
    """Intersects three sorted, non-overlapping timelines."""
    step1 = intersect_two(darkness, visibility)
    return intersect_two(step1, equipment)

def run_benchmark() -> None:
    darkness: Timeline = [(0.0, 100.0), (200.0, 350.0), (400.0, 500.0)]
    visibility: Timeline = [(10.0, 50.0), (60.0, 90.0), (220.0, 310.0), (410.0, 480.0)]
    equipment: Timeline = [(20.0, 80.0), (250.0, 330.0), (420.0, 460.0)]

    iterations = 100_000
    start_time = time.perf_counter()
    for _ in range(iterations):
        _ = intersect_timelines(darkness, visibility, equipment)
    duration = time.perf_counter() - start_time

    print(f"Python reference benchmark: {iterations} iterations took {duration:.4f} seconds.")

if __name__ == "__main__":
    run_benchmark()
--- Bounty #3438: Native Lateralus implementation for timeline intersection

module B3438TimelineIntersect

struct Interval
    start_time: float
    end_time: float

fn max_f(a: float, b: float) -> float
    if a > b then a else b

fn min_f(a: float, b: float) -> float
    if a < b then a else b

fn intersect_two(t1: list[Interval], t2: list[Interval]) -> list[Interval]
    let mut result: list[Interval] = []
    let mut i = 0
    let mut j = 0
    while i < t1.len() and j < t2.len()
        let int1 = t1[i]
        let int2 = t2[j]
        let overlap_start = max_f(int1.start_time, int2.start_time)
        let overlap_end = min_f(int1.end_time, int2.end_time)
        if overlap_start < overlap_end
            result = result + [Interval(start_time: overlap_start, end_time: overlap_end)]
        if int1.end_time < int2.end_time
            i = i + 1
        else
            j = j + 1
    result

fn intersect_three(darkness: list[Interval], visibility: list[Interval], equipment: list[Interval]) -> list[Interval]
    darkness |> intersect_two(visibility) |> intersect_two(equipment)
import pytest
from examples.bounties.b3438_timeline_intersect import intersect_timelines, Timeline

def test_normal_intersection():
    darkness: Timeline = [(0.0, 100.0)]
    visibility: Timeline = [(10.0, 90.0)]
    equipment: Timeline = [(20.0, 80.0)]
    assert intersect_timelines(darkness, visibility, equipment) == [(20.0, 80.0)]

def test_empty_timeline():
    darkness: Timeline = []
    visibility: Timeline = [(10.0, 90.0)]
    equipment: Timeline = [(20.0, 80.0)]
    assert intersect_timelines(darkness, visibility, equipment) == []

def test_disjoint_timeline():
    darkness: Timeline = [(0.0, 10.0)]
    visibility: Timeline = [(20.0, 30.0)]
    equipment: Timeline = [(40.0, 50.0)]
    assert intersect_timelines(darkness, visibility, equipment) == []

def test_boundary_touching_half_open():
    # Half-open intervals: [10, 20) and [20, 30) do not overlap at 20
    darkness: Timeline = [(10.0, 20.0)]
    visibility: Timeline = [(20.0, 30.0)]
    equipment: Timeline = [(10.0, 30.0)]
    assert intersect_timelines(darkness, visibility, equipment) == []