# Tutorial: stdlib/bitmap.ltl — High-Density BitSet, Bit Manipulation & Set Operations

Welcome to the LATERALUS standard library tutorial series. In this installment, we explore `stdlib/bitmap.ltl`, a high-density, memory-efficient bitset implementation designed for ultra-fast bit manipulation, set membership tests, and word-level parallel set arithmetic.

---

## 1. Mathematical Principles & Word-Level Parallelism

A bitset (or bitmap) represents a set of integers $0, 1, \dots, N-1$ as an array of bits rather than an array of objects or bool flags. In LATERALUS, `stdlib/bitmap.ltl` backs this data structure with an array of fixed-width 64-bit unsigned words (`uint64`).

For a universe of size $N$:
- The required number of 64-bit words is given by:
  $$\text{words} = \left\lceil \frac{N}{64} \right\rceil = \lfloor (N + 63) / 64 \rfloor$$
- An arbitrary bit index $k$ maps to:
  - **Word index**: $\lfloor k / 64 \rfloor = k \gg 6$
  - **Bit offset within word**: $k \pmod{64} = k \& 63$

### Word-Level Parallel Set Operations
By operating on entire 64-bit words simultaneously, set operations achieve massive speedups over scalar boolean arrays:
- **Union ($A \cup B$)**: $\text{words}_A[i] \mid \text{words}_B[i]$ for all words $i$.
- **Intersection ($A \cap B$)**: $\text{words}_A[i] \& \text{words}_B[i]$ for all words $i$.
- **Difference ($A \setminus B$)**: $\text{words}_A[i] \& \sim\text{words}_B[i]$ for all words $i$.

---

## 2. API Overview in `stdlib/bitmap.ltl`

The module exposes a clean, high-performance API:

- `Bitmap::new(capacity: int) -> Bitmap` — Allocates a bitset capable of holding `capacity` bits.
- `set(index: int)` — Sets the bit at `index` to `1`.
- `clear(index: int)` — Clears the bit at `index` (`0`).
- `toggle(index: int)` — Flips the bit state at `index`.
- `test(index: int) -> bool` — Returns `true` if the bit is set, otherwise `false`.
- `popcount() -> int` — Computes the population count (Hamming weight) across all words.
- `union(other: Bitmap) -> Bitmap` — Returns the set union.
- `intersection(other: Bitmap) -> Bitmap` — Returns the set intersection.
- `difference(other: Bitmap) -> Bitmap` — Returns the set difference.

---

## 3. Runnable Example

Below is an excerpt from `examples/bitmap_tutorial.ltl` demonstrating bit flags, word boundary mutations, and set operations:

```ltl
import stdlib/bitmap

fn main() -> int {
    let bm = Bitmap::new(128)
    bm.set(0)
    bm.set(63)
    bm.set(64)
    bm.set(127)

    println("Test index 0: " + bm.test(0))
    println("Test index 63: " + bm.test(63))
    println("Test index 64: " + bm.test(64))
    println("Population count: " + bm.popcount())
    return 0
}
```

---

## 4. Algorithmic Complexity

| Operation | Time Complexity | Space Complexity |
|-----------|-----------------|------------------|
| `new(N)`  | $O(\lceil N/64 \rceil)$ | $O(N)$ bits |
| `set`     | $O(1)$          | - |
| `clear`   | $O(1)$          | - |
| `test`    | $O(1)$          | - |
| `toggle`  | $O(1)$          | - |
| `popcount`| $O(W)$ where $W = \lceil N/64 \rceil$ | - |
| `union`   | $O(W)$          | $O(W)$ |