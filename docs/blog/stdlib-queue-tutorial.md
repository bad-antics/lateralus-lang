# FIFO Queues in Lateralus: stdlib/queue.ltl

## 1. Introduction

Queues are the workhorse of breadth-first search, task scheduling,
producer/consumer pipelines, and request buffering: first in, first out.
`stdlib/queue.ltl` implements a queue on a plain list — index `0` is
the front (next to leave), the last index is the back (where new items
arrive).

## 2. Representation

The queue **is** a `list`; every function returns a new list. The
canonical usage is enqueue-at-back / dequeue-at-front:

- `push_back` appends; `push_front` prepends (both ends work — the
  module is effectively a deque with queue-first ergonomics).
- `pop_front`/`pop_back` return `[value, rest]` pairs and are
  nil-safe on empty input.
- `front`/`back` peek without removing; both return `nil` when empty.

## 3. The `stdlib/queue.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` / `from_list` | `() -> list` / `(items) -> list` | queue | front at index 0 |
| `push_back` | `(q, item) -> list` | new queue | enqueue |
| `push_front` | `(q, item) -> list` | new queue | prepend |
| `pop_front` | `(q) -> list` | `[value, rest]` | dequeue; empty → `[nil, q]` |
| `pop_back` | `(q) -> list` | `[value, rest]` | empty → `[nil, q]` |
| `front` / `back` | `(q)` | element | empty → `nil` |
| `size` / `is_empty` | `(q)` | int / bool | |
| `reversed` | `(q) -> list` | reversed | |
| `filter_queue` | `(q, pred) -> list` | filtered | order preserved |
| `map_queue` | `(q, func) -> list` | mapped | element-wise |
| `drain` | `(q, n) -> list` | `[drained, remaining]` | `min(n, len)` |
| `concat` | `(a, b) -> list` | joined | `a + b` |
| `to_string` | `(q) -> str` | debug string | `"Queue(...)"` |

## 4. Pinned Edge-Case Vectors

- `pop_front([1,2,3])` → `[1, [2,3]]` — the **oldest** element leaves
  first; callers index `r[0]` for the value, `r[1]` for the rest.
- `pop_front([])` / `pop_back([])` → `[nil, []]` — pops never fail.
- `drain([1,2,3,4,5], 2)` → `[[1,2], [3,4,5]]` and
  `drain([1,2], 10)` → `[[1,2], []]` — drain clamps at `min(n, len)`.
- `drain(q, 0)` → `[[], q]` — a zero drain returns everything as
  remaining.
- `filter_queue([1,2,3,4,5], even)` → `[2,4]` — predicate pass-through
  preserves order.
- `concat([], [1])` → `[1]` — concatenation is plain list append.

## 5. Runnable Example

`examples/queue_tutorial.ltl` walks FIFO enqueue/dequeue, both-end
operations, and every bulk helper — run it with
`lateralus run examples/queue_tutorial.ltl`.

## 6. Exercises

1. Implement `queue_peek_n(q, n)` returning the first `n` elements
   without removing them.
2. Write a round-robin scheduler: `pop_front` → process → `push_back`.
3. Use `drain` to implement batch processing with a remainder.
4. Build `queue_flatten(q_of_qs)` using `concat` in a fold.
