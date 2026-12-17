# Binary Heaps in Lateralus

`stdlib/heap.ltl` is an array-backed min-heap: `push` sifts up, `pop`
returns `[min, rest]`, `heap_sort` drains the heap into sorted order.

## The fixed vectors

```lateralus
let h = from_list([5, 3, 8, 1])
assert peek(h) == 1
let p = pop(h)
assert p[0] == 1                      // min first
assert heap_sort([5, 3, 8, 1]) == [1, 3, 5, 8]
assert heap_sort([2, 2, 1]) == [1, 2, 2]   // ties preserved (stable drain)
```

Parent at `(i-1)/2`, children at `2i+1`/`2i+2` — all via integer index
math. `heap_sort` = `from_list` + repeated `pop`. All vectors pinned in
`tests/stdlib_heap_tutorial.ltl` (inline-mirror per #260).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_heap_tutorial.ltl
python -m lateralus_lang run examples/heap_tutorial.ltl
```
