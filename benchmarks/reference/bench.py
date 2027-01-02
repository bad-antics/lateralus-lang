"""Python reference implementations matching benchmarks/src/*.ltl exactly."""
import math
import sys


def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def sieve(n):
    is_prime = [True] * (n + 1)
    is_prime[0] = False
    is_prime[1] = False
    p = 2
    while p * p <= n:
        if is_prime[p]:
            j = p * p
            while j <= n:
                is_prime[j] = False
                j += p
        p += 1
    return sum(1 for x in is_prime if x)


def mandelbrot(width, height, max_iter):
    total = 0
    for y in range(height):
        for x in range(width):
            cx = -2.0 + (x / width) * 3.0
            cy = -1.5 + (y / height) * 3.0
            zx = 0.0
            zy = 0.0
            i = 0
            while i < max_iter:
                zx2 = zx * zx
                zy2 = zy * zy
                if zx2 + zy2 > 4.0:
                    break
                new_zx = zx2 - zy2 + cx
                zy = 2.0 * zx * zy + cy
                zx = new_zx
                i += 1
            total += i
    return total


def nbody(n_bodies, iterations):
    xs = [0.0, 4.84, 8.34, 12.89, 15.37]
    ys = [0.0, 1.16, 4.12, 11.73, 25.92]
    vxs = [0.0, 0.00166, 0.00277, 0.00296, 0.00268]
    vys = [0.0, 0.00769, 0.00499, 0.00237, 0.00150]
    ms = [39.47, 0.0377, 0.113, 0.0349, 0.0534]
    for _ in range(iterations):
        for i in range(n_bodies):
            for j in range(i + 1, n_bodies):
                dx = xs[i] - xs[j]
                dy = ys[i] - ys[j]
                d2 = dx * dx + dy * dy + 0.0001
                d = math.sqrt(d2)
                mag = 0.01 / (d2 * d)
                vxs[i] -= dx * ms[j] * mag
                vys[i] -= dy * ms[j] * mag
                vxs[j] += dx * ms[i] * mag
                vys[j] += dy * ms[i] * mag
        for k in range(n_bodies):
            xs[k] += 0.01 * vxs[k]
            ys[k] += 0.01 * vys[k]
    return sum(xs) + sum(ys)


class Tree:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right


def make_tree(depth):
    if depth == 0:
        return 0
    return Tree(make_tree(depth - 1), make_tree(depth - 1))


def check_tree(node):
    if node == 0:
        return 1
    return 1 + check_tree(node.left) + check_tree(node.right)


def daily_stock_span(prices):
    """
    Calculate the stock span for each day using a monotonic stack.
    
    The span of a day is the number of consecutive days (including the current day)
    where the price was less than or equal to the current day's price.
    
    Uses a monotonic decreasing stack for O(n) time complexity.
    """
    n = len(prices)
    if n == 0:
        return []
    
    spans = [0] * n
    # Stack stores indices of prices in decreasing order
    stack = []
    
    for i in range(n):
        # Pop all indices where price is less than or equal to current price
        while stack and prices[stack[-1]] <= prices[i]:
            stack.pop()
        
        # Span is distance to previous greater element (or i+1 if none)
        if stack:
            spans[i] = i - stack[-1]
        else:
            spans[i] = i + 1
        
        # Push current index
        stack.append(i)
    
    return spans


def stock_span_benchmark():
    """
    Benchmark stock span algorithm with realistic data.
    
    Generates 1000 days of stock prices with realistic volatility
    and computes the span for each day.
    """
    import random
    random.seed(42)
    
    # Generate realistic stock prices with random walk
    prices = [100.0]
    for _ in range(999):
        # Random walk with slight upward drift
        change = random.gauss(0.001, 0.02)  # 0.1% drift, 2% volatility
        new_price = prices[-1] * (1 + change)
        prices.append(new_price)
    
    # Compute spans
    spans = daily_stock_span(prices)
    
    # Return sum of spans as a checksum
    return sum(spans)


BENCHMARKS = {
    "fib": lambda: fib(32),
    "sieve": lambda: sieve(50000),
    "mandelbrot": lambda: mandelbrot(150, 100, 255),
    "nbody": lambda: nbody(5, 5000),
    "binary_trees": lambda: check_tree(make_tree(12)),
    "stock_span": lambda: stock_span_benchmark(),
}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "fib"
    print(BENCHMARKS[name]())
