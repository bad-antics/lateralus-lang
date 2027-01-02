"""Python reference implementation for detecting replayed rows at export boundaries.

Given two consecutive exports (ordered row-ID streams), find the longest suffix
of the first that exactly matches a prefix of the second. This detects when
exports repeat a block at the page boundary.

Example: [4,7,9,7] and [7,9,7,2,7] → overlap is 3 (the [7,9,7] part)
"""
import sys
import time


def find_replay_overlap(first: list[int], second: list[int]) -> int:
    """Find longest suffix of first that matches prefix of second.
    
    Returns the overlap length (0 if no overlap).
    """
    if not first or not second:
        return 0
    
    # Try from longest possible overlap down to 1
    max_overlap = min(len(first), len(second))
    for overlap in range(max_overlap, 0, -1):
        # Check if suffix of first matches prefix of second
        if first[-overlap:] == second[:overlap]:
            return overlap
    
    return 0


def get_new_tail(second: list[int], overlap: int) -> list[int]:
    """Get the new tail after removing the overlapping prefix."""
    return second[overlap:]


def run_test_case(name: str, first: list[int], second: list[int], expected_overlap: int) -> bool:
    """Run a single test case and verify correctness."""
    overlap = find_replay_overlap(first, second)
    new_tail = get_new_tail(second, overlap)
    
    passed = overlap == expected_overlap
    status = "✓" if passed else "✗"
    print(f"{status} {name}: overlap={overlap} (expected {expected_overlap}), new_tail={new_tail}")
    return passed


def run_benchmark(iterations: int) -> float:
    """Run benchmark and return elapsed time in seconds."""
    # Generate deterministic test data
    first = list(range(10000))
    second = list(range(5000, 15000))
    
    start = time.perf_counter()
    for _ in range(iterations):
        find_replay_overlap(first, second)
    elapsed = time.perf_counter() - start
    
    return elapsed


def main():
    """Run test cases and benchmark."""
    print("=== Replay Detection Test Cases ===")
    
    # Test case 1: Example from issue
    passed = run_test_case(
        "Issue example",
        [4, 7, 9, 7],
        [7, 9, 7, 2, 7],
        3
    )
    
    # Test case 2: Empty streams
    passed &= run_test_case("Empty first", [], [1, 2, 3], 0)
    passed &= run_test_case("Empty second", [1, 2, 3], [], 0)
    passed &= run_test_case("Both empty", [], [], 0)
    
    # Test case 3: Zero overlap
    passed &= run_test_case("Zero overlap", [1, 2, 3], [4, 5, 6], 0)
    
    # Test case 4: Full replay (complete overlap)
    passed &= run_test_case("Full replay", [1, 2, 3], [1, 2, 3], 3)
    
    # Test case 5: Repeated pattern
    passed &= run_test_case("Repeated pattern", [1, 2, 1, 2], [1, 2, 3, 4], 2)
    
    # Test case 6: Single element overlap
    passed &= run_test_case("Single element", [1, 2, 3], [3, 4, 5], 1)
    
    # Test case 7: Second is subset of first's suffix
    passed &= run_test_case("Second subset", [1, 2, 3, 4, 5], [3, 4, 5], 3)
    
    print(f"\n{'All tests passed!' if passed else 'Some tests failed!'}")
    
    # Benchmark
    print("\n=== Benchmark ===")
    iterations = 100
    elapsed = run_benchmark(iterations)
    print(f"{iterations} iterations in {elapsed:.4f}s ({elapsed/iterations*1000:.2f}ms per call)")
    
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
