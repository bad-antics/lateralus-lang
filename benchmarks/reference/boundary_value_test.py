```python
def generate_boundary_values(ranges):
    test_data = []
    for r in ranges:
        min_val, max_val, inclusive_min, inclusive_max = r
        test_data.extend([
            min_val - 1, min_val, min_val + 1,
            (min_val + max_val) // 2, max_val - 1, max_val, max_val + 1
        ])
    test_data = sorted(set(test_data))
    valid_flags = [(x >= min_val and x <= max_val) for x in test_data]
    return test_data, valid_flags

# Example usage
ranges = [(1, 10, True, True), (15, 20, False, True)]
test_data, valid_flags = generate_boundary_values(ranges)
print(test_data)
print(valid_flags)
```