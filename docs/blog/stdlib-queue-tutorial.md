# stdlib/queue — FIFO/deque toolkit in Lateralus

`stdlib/queue.ltl` is a double-ended queue over a plain list with the front at
index 0: `push_back`/`push_front` are O(n) copies (fine for tutorial-scale data),
pops return `[value, new_queue]` pairs, and bulk helpers (`filter`, `map`,
`drain`, `concat`) all return fresh queues.

## API

| group | fns |
|---|---|
| build | `new()`, `from_list(items)` |
| ends | `push_back(q, x)`, `push_front(q, x)`, `pop_front(q)`, `pop_back(q)` |
| peek | `front(q)`, `back(q)` — `nil` when empty |
| size | `size(q)`, `is_empty(q)` |
| bulk | `reversed(q)`, `filter_queue(q, pred)`, `map_queue(q, fn)`, `drain(q, n)`, `concat(a, b)` |
| display | `to_string(q)` → `Queue([...])` |

## Walkthrough (pinned)

```text
q  = push_back(push_back(push_front(new(), "z"), "a"), "b")   → [z, a, b]
front(q) = z · back(q) = b · size(q) = 3
pop_front(q) → ["z", [a, b]]        // FIFO: z entered first via push_front
pop_back(["a","b"]) → ["b", [a]]

q2 = from_list([1,2,3,4,5])
filter_queue(q2, x % 2 == 0) = [2, 4]
map_queue(q2, x * 10)        = [10, 20, 30, 40, 50]
reversed(q2)                 = [5, 4, 3, 2, 1]
drain(q2, 2)                 = [[1, 2], [3, 4, 5]]
concat([1], [2,3])           = [1, 2, 3]

to_string(from_list(["x"])) = Queue(['x'])   // Python-style repr of inner list
is_empty(new()) = true · front([]) = nil · pop_front([])[0] = nil
```

## Files

- `examples/queue_tutorial.ltl` — runnable demo
- `tests/stdlib_queue_tutorial.ltl` — pinned vectors, 3 test fns

## Verify

```sh
python -m lateralus_lang check examples/queue_tutorial.ltl   # ✓ OK
python -m lateralus_lang run   examples/queue_tutorial.ltl   # prints pinned block
python -m lateralus_lang check tests/stdlib_queue_tutorial.ltl
```

Pinned tests executed: **3/3 PASS**.

## Notes (honest)

- **Name collision found & worked around:** the stdlib defines
  `reversed(q) { return reverse(q) }`, but the runner's `reverse` shim calls
  Python's `reversed(...)` — a module-level `fn reversed` shadows it and the
  pair recurses until `RecursionError`. The mirror builds the reversed list
  with an explicit index loop instead. Worth an upstream fix in
  `stdlib/queue.ltl`.
- `to_string` prints the inner list with Python repr → `Queue(['x'])`, not
  `Queue([x])` — pinned exactly as printed.
