# Iterator Combinators in Lateralus: stdlib/iter.ltl

## 1. Introduction

`stdlib/iter.ltl` provides 34 functions for constructing, transforming,
and consuming iterators — `map`/`filter`/`take`/`zip`/`reduce` style
pipelines without callback soup. An iterator is a map
`{"_type":"iter","source":list,"index":0,"transforms":[],"len":n}`.

**Important**: despite the "lazy" doc comment, transforms are
**eager** — each `iter_*` function calls `collect` and rebuilds via
`from_list`, so intermediate iterators materialise immediately.

## 2. Construction

| Function | Signature | Notes |
|---|---|---|
| `from_list` | `(lst) -> map` | wrap any list |
| `range_iter` | `(start, stop) -> map` | `[start, stop)`, step 1 |
| `range_step` | `(start, stop, step) -> map` | negative step counts down while `i > stop` |
| `repeat` | `(value, n) -> map` | `n<=0` → empty |
| `empty` / `once` | `(value)` | empty / singleton |

## 3. Transforms

`iter_map`, `iter_filter`, `iter_take`, `iter_skip`,
`iter_take_while`, `iter_skip_while`, `iter_flat_map`,
`iter_enumerate`, `iter_zip`, `iter_chain`, `iter_unique`,
`iter_chunks`, `iter_windows` — each takes an iterator plus args and
returns a new iterator.

Notable semantics:

- `iter_take(it, n)` with `n <= 0` yields empty (the `i >= n` break
  fires on the first element).
- `iter_skip` with `n >= len` returns `empty()`.
- `iter_zip` truncates to the **shorter** input.
- `iter_unique` dedupes by **`to_str(x)`** — `1` and `"1"` collide;
  first occurrence wins.
- `iter_enumerate` yields `{"index": i, "value": x}` maps.
- `iter_chunks`/`iter_windows` produce lists-of-lists; `size` larger
  than the input yields no windows.

## 4. Terminals

| Function | Returns | Notes |
|---|---|---|
| `collect` | `list` | validates `_type=="iter"`, throws `TypeError` otherwise |
| `iter_reduce` / `iter_fold` | accumulator | `f(acc, x)` left fold |
| `iter_sum` / `iter_product` | number | `0`/`1` init |
| `iter_count` | `int` | `len(collect)` |
| `iter_any` / `iter_all` | `bool` | short-circuit |
| `iter_find` | map | `{"_tag":"Some","value":x,"is_some":true}` or `{"_tag":"None","is_some":false}` |
| `iter_position` | `int` | index or `-1` |
| `iter_min` / `iter_max` | element | **throws `ValueError` on empty** |
| `iter_for_each` | — | applies `f`, returns nothing |
| `iter_to_map` | `map` | `{key_fn(x): val_fn(x)}` |

## 5. Pinned Vectors

- `range_step(5, 0, -2)` → `[5,3,1]`; `range_step(0, 5, -1)` → `[]`
  (wrong-sign step produces empty, not an error).
- `iter_unique([1,"1",2])` → `[1,2]` — the `to_str` collision drops
  `"1"`.
- `iter_find` miss returns the `None` dict shape, not `nil`.
- `iter_position` miss → `-1`; `iter_zip` truncates;
  `iter_windows` of size > len → `[]`.

## 6. Runnable Example

`examples/iter_tutorial.ltl` chains construction → transforms →
terminals — run it with `lateralus run examples/iter_tutorial.ltl`.

## 7. Exercises

1. Implement `iter_take_last(it, n)` via `iter_skip(it, count-n)`.
2. Write `iter_flat_map` usage for CSV row splitting.
3. Build `iter_group_by` on top of `iter_to_map` + lists.
4. Compare eager `iter_*` pipelines vs hand-written loops on 10k items.
