"""
Largest Rectangle in Histogram solver in Python (reference) and Lateralus (.ltl).
Uses the standard linear-time O(N) monotonic stack algorithm.
"""

def largest_rectangle_area(heights: list[int]) -> int:
    stack = []
    max_area = 0
    n = len(heights)
    for i in range(n + 1):
        h = 0 if i == n else heights[i]
        while stack and heights[stack[-1]] > h:
            height = heights[stack.pop()]
            if not stack:
                width = i
            else:
                width = i - stack[-1] - 1
            area = height * width
            if area > max_area:
                max_area = area
        stack.append(i)
    return max_area

if __name__ == "__main__":
    test_cases = [
        [],
        [5],
        [2, 1, 5, 6, 2, 3],
        [2, 4],
        [1, 2, 3, 4, 5],
        [5, 4, 3, 2, 1],
    ]
    for tc in test_cases:
        print(f"hist: {tc} -> max rect: {largest_rectangle_area(tc)}")