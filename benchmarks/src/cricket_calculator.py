```python
def calculate_cricket_score(batsmen_scores, overs_played):
    total_runs = sum(batsmen_scores)
    strike_rotation = (overs_played * 6) % len(batsmen_scores)
    current_run_rate = total_runs / overs_played if overs_played > 0 else 0
    return total_runs, strike_rotation, current_run_rate

# Test cases
def test_cricket_calculator():
    assert calculate_cricket_score([10, 20, 30], 2) == (60, 0, 30.0)
    assert calculate_cricket_score([5, 15, 25], 3) == (45, 0, 15.0)
    assert calculate_cricket_score([0, 0, 0], 1) == (0, 0, 0.0)
    assert calculate_cricket_score([1, 2, 3], 0) == (6, 0, 0.0)
    assert calculate_cricket_score([10, 20, 30], 1.5) == (60, 3, 40.0)

test_cricket_calculator()
```