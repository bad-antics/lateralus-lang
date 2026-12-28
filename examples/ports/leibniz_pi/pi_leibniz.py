```python
SCALE = 10**15

def leibniz_pi(n):
    pi = 0
    for i in range(n):
        term = (-1)**i / (2*i + 1)
        pi += term
    return int(pi * SCALE)

if __name__ == "__main__":
    n = 10000
    result = leibniz_pi(n)
    print(f"Computed Pi: {result}")
```