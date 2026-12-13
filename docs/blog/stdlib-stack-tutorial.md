# Stacks in Lateralus: stdlib/stack.ltl

## 1. Introduction

A stack is the simplest useful data structure: last-in, first-out. Undo
histories, call stacks, depth-first traversals, and expression parsing
all reduce to "push, pop, peek". `stdlib/stack.ltl` implements a stack
directly on top of Lateralus lists — no wrapper type, just list
operations with stack semantics — which makes it trivial to inspect,
serialise, and compose.

## 2. Representation

The stack **is** a `list`. The convention is:

- The **last element is the top** of the stack.
- `push` appends; `pop` removes and returns the last element.
- Every operation returns a **new** list — stacks are immutable values,
  matching Lateralus's functional style.

Because a stack is just a list, you can pass one to any list function,
print it directly, or store it in a struct field without conversion.

## 3. The `stdlib/stack.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `() -> list` | `[]` | empty stack |
| `from_list` | `(items: list) -> list` | copy | last elem = top |
| `push` | `(s, item) -> list` | new stack | append at top |
| `pop` | `(s: list) -> list` | `[value, rest]` | empty → `[nil, s]` |
| `peek` | `(s: list)` | top value | empty → `nil` |
| `size` | `(s: list) -> int` | depth | `len(s)` |
| `is_empty` | `(s: list) -> bool` | emptiness test | |
| `contains` | `(s, item) -> bool` | membership | linear scan |
| `reversed` | `(s: list) -> list` | reversed list | bottom↔top swap |
| `swap_top` | `(s: list) -> list` | new stack | needs ≥2 elems |
| `dup` | `(s: list) -> list` | new stack | duplicates top |
| `drop` | `(s, n: int) -> list` | new stack | removes top `n` |
| `map_stack` | `(s, func) -> list` | new stack | element-wise map |
| `fold` | `(s, init, func)` | accumulator | bottom→top order |
| `clear` | `(s: list) -> list` | `[]` | |
| `to_string` | `(s: list) -> str` | debug string | `"Stack(...)"` |

## 4. Pinned Edge-Case Vectors

The tests pin the behaviours that matter in real code:

- `pop([])` → `[nil, []]` — **pop never fails**; it returns a
  two-element `[value, rest]` pair, and an empty stack yields `nil`
  for the value.
- `peek([])` → `nil` — peeking is non-destructive and safe.
- `swap_top` on a stack with fewer than 2 elements returns the stack
  **unchanged** — no error, no partial swap.
- `dup([])` → `[]` — duplicating an empty stack is a no-op.
- `drop(s, n)` clamps at the bottom: `drop([1,2], 5)` → `[]`, and
  `drop(s, 0)` → `s`.
- `fold` iterates **bottom to top** (list order), so
  `fold([1,2,3,4], 0, add)` → `10`.
- `pop([1,2,3])` → `[3, [1,2]]` — callers must index `r[0]` for the
  value and `r[1]` for the remaining stack.

## 5. Runnable Example

`examples/stack_tutorial.ltl` walks through construction, push/pop/peek,
queries, stack algebra (`swap_top`/`dup`/`drop`), and the functional
helpers `map_stack`/`fold` — run it with
`lateralus run examples/stack_tutorial.ltl`.

## 6. Exercises

1. Implement `stack_contains_all(s, items)` using `contains`.
2. Write `stack_sort(s)` by popping everything into a list, sorting,
   and rebuilding — remember the top lands last.
3. Build an undo stack: `push` snapshots, `pop` restores.
4. Use `fold` to compute a running maximum without indexing.
