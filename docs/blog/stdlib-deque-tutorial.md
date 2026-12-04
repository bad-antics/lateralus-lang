# Double-Ended Queues in Lateralus: stdlib/deque.ltl

## 1. Introduction

A deque (double-ended queue) supports push and pop at **both** ends —
the data structure behind sliding-window algorithms, palindrome
checkers, BFS with stack/queue hybrid access, and undo/redo buffers.
`stdlib/deque.ltl` implements one directly on lists: index `0` is the
front, the last index is the back.

## 2. Representation

Like `stdlib/stack.ltl`, a deque **is** a plain `list` — every
operation returns a new list, keeping values immutable and easy to
serialise. The only convention is which end is "front":

- `front`/`back` peek at `d[0]` and `d[len(d)-1]`.
- `pop_front`/`pop_back` return `[value, rest]` pairs, exactly like
  `stack.pop`.

## 3. The `stdlib/deque.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `() -> list` | `[]` | empty deque |
| `from_list` | `(items) -> list` | copy | preserves order |
| `repeat` | `(value, n) -> list` | `[v×n]` | `n<=0` → `[]` |
| `push_front` | `(d, item) -> list` | new deque | prepend |
| `push_back` | `(d, item) -> list` | new deque | append |
| `pop_front` | `(d) -> list` | `[value, rest]` | empty → `[nil, d]` |
| `pop_back` | `(d) -> list` | `[value, rest]` | empty → `[nil, d]` |
| `front` / `back` | `(d)` | element | empty → `nil` |
| `size` / `is_empty` | `(d)` | int / bool | |
| `contains` | `(d, value) -> bool` | membership | linear scan |
| `at` | `(d, index) -> ` | element | out-of-range → `nil` |
| `rotate_left` | `(d, n) -> list` | rotated | `n % len` |
| `rotate_right` | `(d, n) -> list` | rotated | `n % len` |
| `reverse` | `(d) -> list` | reversed | |
| `extend` | `(d, items) -> list` | appended at back | |
| `extend_front` | `(d, items) -> list` | prepended | |
| `remove_all` | `(d, value) -> list` | filtered | keeps order |
| `clear` / `to_list` | `(d)` | `[]` / copy | |

## 4. Pinned Edge-Case Vectors

- `pop_front([])` and `pop_back([])` → `[nil, []]` — pops are
  nil-safe and return the `[value, rest]` pair contract.
- `front([])`/`back([])` → `nil`; `at(d, -1)` and `at(d, len(d))` →
  `nil` — all accessors bounds-check.
- `rotate_left([1,2,3], 5)` → `[3,1,2]` — rotation is **modulo
  length**: `5 % 3 == 2`, so it equals `rotate_left` by 2.
  `rotate_left(d, len(d))` is the identity.
- `rotate_right([1,2,3,4], 1)` → `[4,1,2,3]` and
  `rotate_right([1,2,3,4], 2)` → `[3,4,1,2]`.
- `remove_all([1,2,1,3,1], 1)` → `[2,3]` — removes **every**
  occurrence while preserving order.
- `repeat("x", 0)` → `[]`.

## 5. Runnable Example

`examples/deque_tutorial.ltl` demonstrates construction, end-wise
push/pop, queries, modulo rotation, and the transform helpers — run it
with `lateralus run examples/deque_tutorial.ltl`.

## 6. Exercises

1. Implement `is_palindrome(d)` by popping front and back together.
2. Write `sliding_max(window, k)` using `rotate` + `at`.
3. Build a task scheduler that `push_front`s urgent items and
   `pop_back`s routine ones.
4. Use `remove_all` + `extend_front` to implement a filter-then-prepend
   pipeline.
