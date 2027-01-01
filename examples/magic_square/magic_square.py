"""Odd-order magic squares by the Siamese method."""


def magic_square(n):
    """Return an n x n magic square for positive odd n."""
    if n < 1 or n % 2 == 0:
        raise ValueError("n must be a positive odd integer")
    square = [[0] * n for _ in range(n)]
    row, col = 0, n // 2
    for value in range(1, n * n + 1):
        square[row][col] = value
        next_row, next_col = (row - 1) % n, (col + 1) % n
        if square[next_row][next_col]:
            row = (row + 1) % n
        else:
            row, col = next_row, next_col
    return square


def magic_constant(n):
    return n * (n * n + 1) // 2


def is_magic(square):
    n = len(square)
    if n == 0 or any(len(row) != n for row in square):
        return False
    target = magic_constant(n)
    lines = list(square)
    lines += [[square[r][c] for r in range(n)] for c in range(n)]
    lines.append([square[i][i] for i in range(n)])
    lines.append([square[i][n - 1 - i] for i in range(n)])
    return all(sum(line) == target for line in lines)


if __name__ == "__main__":
    for row in magic_square(5):
        print(row)
