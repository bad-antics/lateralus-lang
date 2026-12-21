# Deques in Lateralus

`stdlib/deque.ltl` is a functional double-ended queue: every mutation
returns a new deque, every pop returns `[value, new_deque]` — no hidden
state, easy to test.

## The fixed vectors

```lateralus
let d = push_back(push_front([], 2), 1)   // front=1 … back=2
assert d == [1, 2]
let p = pop_front([1, 2, 3])
assert p == [1, [2, 3]]                  // [value, rest]
assert rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
assert reverse([1, 2, 3]) == [3, 2, 1]
assert contains([1, 2, 3], 2)
```

The `[value, rest]` pop convention mirrors `heap.pop` — pair it with
destructuring via index (`p[0]`, `p[1]`).

## Pinned vectors

All five shapes pinned in `tests/stdlib_deque_tutorial.ltl`
(inline-mirror per #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_deque_tutorial.ltl
python -m lateralus_lang run examples/deque_tutorial.ltl
```
