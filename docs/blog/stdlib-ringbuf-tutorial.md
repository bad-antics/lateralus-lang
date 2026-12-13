# Ring Buffers in Lateralus: stdlib/ringbuf.ltl

## 1. Introduction

A ring buffer (circular buffer) is a fixed-capacity FIFO: when full,
the oldest element is overwritten rather than growing the structure.
It underpins audio streams, log buffers, rate limiters, and anywhere
bounded memory matters. `stdlib/ringbuf.ltl` implements one as a
five-element list `[capacity, head, tail, count, items]`.

## 2. Internal Representation

```
buf = [cap, head, tail, count, items]
```

- `items` — fixed-length list of length `cap`, nil-filled by `new`.
- `head` — slot index of the **oldest** element.
- `tail` — slot index where the **next** push writes.
- `count` — live element count, capped at `cap`.

Both `head` and `tail` advance **modulo capacity**, so the logical
element order is `(head + i) % cap` for `i in [0, count)`.

## 3. The `stdlib/ringbuf.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `(capacity) -> list` | buffer | nil-filled slots |
| `from_list` | `(items) -> list` | buffer | capacity = len(items) |
| `capacity` / `count` | `(buf)` | int | `buf[0]` / `buf[3]` |
| `is_empty` / `is_full` | `(buf) -> bool` | state | `count==0` / `count==cap` |
| `push` | `(buf, item) -> list` | new buf | **overwrites oldest when full** |
| `pop` | `(buf) -> list` | `[value, buf]` | empty → `[nil, buf]` |
| `peek_front` / `peek_back` | `(buf)` | element | empty → `nil` |
| `to_list` | `(buf) -> list` | contents | oldest → newest |
| `clear` | `(buf) -> list` | emptied buf | keeps capacity |
| `at` | `(buf, index)` | element | logical index; OOB → `nil` |
| `map_buf` | `(buf, f) -> list` | new buf | **see quirk below** |
| `drain` | `(buf) -> list` | contents list | copy of `to_list` |

## 4. Pinned Edge-Case Vectors

- **Overwrite semantics**: `from_list([1,2,3])` then `push(4)` →
  `to_list` = `[2,3,4]` — pushing on a full buffer drops the oldest
  element; `count` stays at capacity. Another push gives `[3,4,5]`.
- **Wrap-around**: after 3 pushes into `new(3)`, `tail == 0` again —
  the write position cycles modulo capacity.
- **Pop pair**: `pop` returns `[value, new_buf]`; after overflow the
  popped value is the oldest *surviving* element.
- **`map_buf` capacity quirk**: `map_buf` rebuilds via `from_list`,
  so the resulting buffer's capacity equals the element count, not the
  original capacity. `map_buf` on a 2-element buffer inside `new(5)`
  yields `capacity == 2`.
- **`drain` does not consume**: it returns `to_list(buf)` — a copy.
  The buffer is unchanged (all operations are immutable anyway).
- `at` uses **logical** indexing: `at(buf, 0)` is always the oldest
  element regardless of the physical `head` slot.

## 5. Runnable Example

`examples/ringbuf_tutorial.ltl` demonstrates construction, wrap-around
push, overflow behaviour, pop/peek, and the view/transform helpers —
run it with `lateralus run examples/ringbuf_tutorial.ltl`.

## 6. Exercises

1. Implement `push_or_reject(buf, item)` that refuses (returns the buf
   unchanged plus a flag) when `is_full`.
2. Write a `last_n(stream, n)` helper using `drain` semantics.
3. Build a moving-average calculator with a fixed-capacity buffer.
4. Use `at` + `count` to implement random access over the logical
   contents.
