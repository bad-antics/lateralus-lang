# Binary Min-Heaps in Lateralus: stdlib/heap.ltl

## 1. Introduction

A heap gives you `O(log n)` insert and extract-min — the primitive
behind priority queues, Dijkstra's algorithm, heap sort, and "top-k"
queries. `stdlib/heap.ltl` implements a **binary min-heap** as a plain
list in heap order, so `peek` is always the smallest element.

## 2. Heap Order

For a list `h`, the heap invariant is:

- `h[i] <= h[2i+1]` and `h[i] <= h[2i+2]` whenever those children exist.
- Parent of index `i` is `(i-1) / 2` (integer division).

`push` appends then **sifts up**; `pop` moves the last element to the
root then **sifts down**. Both run in `O(log n)` comparisons.

## 3. The `stdlib/heap.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `() -> list` | `[]` | empty heap |
| `from_list` | `(items) -> list` | heap | heapify via repeated push |
| `push` | `(h, value) -> list` | new heap | sift-up |
| `pop` | `(h) -> list` | `[min, heap]` | empty → `[nil, h]` |
| `peek` | `(h)` | min element | empty → `nil` |
| `size` / `is_empty` | `(h)` | int / bool | |
| `push_pop` | `(h, value) -> list` | `[popped, heap]` | one sift, not two |
| `replace` | `(h, value) -> list` | `[old_min, heap]` | root replacement |
| `n_smallest` | `(h, n) -> list` | sorted list | pops `min(n, size)` |
| `merge` | `(h1, h2) -> list` | heap | pushes all of `h2` |
| `heap_sort` | `(items) -> list` | sorted | ascending |

## 4. Pinned Edge-Case Vectors

- `pop([1,3,2])` → `[1, [2,3]]` — after removing the root, the **last**
  element (`2`) moves to the root and sifts down; `[2,3]` stays
  heap-ordered.
- `from_list([3,1,2])` → `[1,3,2]` — deterministic array state is
  asserted directly: `1` sifts to root, `3` stays at index 1.
- `push_pop(h, v)` when `v <= root` returns `[v, h]` — the pushed value
  *is* the new minimum and the heap is unchanged (it never entered).
- `push_pop(h, v)` when `v > root` returns `[old_min, h']` with `v`
  sifted down: `push_pop([1,3,2], 5)` → `[1, [2,3,5]]`.
- `replace([], v)` → `[nil, [v]]` — replacing an empty heap creates a
  singleton.
- `n_smallest` pops repeatedly, so results come out **sorted
  ascending**; `n > size` clamps to the full heap.
- `pop([])` → `[nil, []]`, `pop([7])` → `[7, []]` — both edges safe.

## 5. Runnable Example

`examples/heap_tutorial.ltl` builds a heap, exercises push/pop and the
combined `push_pop`/`replace`, then demos `n_smallest`, `merge`, and
`heap_sort` — run it with `lateralus run examples/heap_tutorial.ltl`.

## 6. Exercises

1. Implement `heap_push_all(h, items)` via `merge`.
2. Write `top_k(items, k)` = `n_smallest(from_list(items), k)`.
3. Use `heap_sort` to sort descending by pushing negated values.
4. Build a median tracker: two heaps (this module is min-only — pair
   with negation for the max side).
