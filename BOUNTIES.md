# Lateralus Bounties

Welcome to the Lateralus micro-bounty program. Claim a bounty by submitting a pull request implementing the requested feature or benchmark.

## Available Bounties

| ID | Title | Reward | Component | Status |
|----|-------|--------|-----------|--------|
| B-3650 | Python port — days until the next strictly warmer day | $25 | Other | Open |

---

## Solutions

### B-3650: Days Until the Next Strictly Warmer Day

#### Python Reference Solution
```python
def daily_temperatures(temperatures: list[int]) -> list[int]:
    n = len(temperatures)
    ans = [0] * n
    stack = []  # stores indices
    for i, t in enumerate(temperatures):
        while stack and temperatures[stack[-1]] < t:
            idx = stack.pop()
            ans[idx] = i - idx
        stack.append(i)
    return ans

if __name__ == "__main__":
    print(daily_temperatures([18, 18, 16, 21, 20]))  # Expected: [3, 2, 1, 0, 0]
```

#### Lateralus Reference Solution
```lateralus
fn daily_temperatures(temperatures: list[int]) -> list[int] {
    let n = len(temperatures)
    let mut ans = [0; n]
    let mut stack: list[int] = []
    
    for i in 0..n {
        let t = temperatures[i]
        while len(stack) > 0 {
            let top_idx = stack[len(stack) - 1]
            if temperatures[top_idx] < t {
                stack = stack[0..(len(stack) - 1)]
                ans[top_idx] = i - top_idx
            } else {
                break
            }
        }
        stack = push(stack, i)
    }
    return ans
}
```