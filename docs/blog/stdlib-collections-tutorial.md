# List Operations and Functional Combinators in Lateralus: stdlib/collections.ltl

## 1. Introduction

Half of everyday programming is moving items in and out of lists —
taking the first element, dropping the last, finding an index, grouping
by a key. The other half is doing it functionally: map a function over
each element, keep the ones that match, fold everything into one
accumulator. `stdlib/collections.ltl` packages both halves into 27
functions with consistent, mostly-total semantics.

This tutorial covers the API surface, the edge cases the implementation
actually has (all pinned in the test file), and a runnable example.

## 2. The `stdlib/collections.ltl` API

### Slicing family

| Function | Behaviour |
| :--- | :--- |
| `collections_append(lst, x)` | New list with `x` at the end |
| `collections_prepend(x, lst)` | New list with `x` at the front |
| `collections_head(lst)` | First element; throws `IndexError` on `[]` |
| `collections_tail(lst)` | All but first; throws on `[]` |
| `collections_last(lst)` | Last element; throws on `[]` |
| `collections_init(lst)` | All but last; throws on `[]` |
| `collections_take(lst, n)` | First `n`; **clamps** past the end (Python slice) |
| `collections_drop(lst, n)` | All but first `n`; clamps to `[]` |
| `collections_concat(a, b)` | `a + b` |

### Search and predicates

| Function | Behaviour |
| :--- | :--- |
| `collections_contains_item(lst, x)` | First-match scan, `bool` |
| `collections_index_of_item(lst, x)` | Index of first match, `-1` if absent |
| `collections_count_where(lst, pred)` | Count of `pred(x) == true` |
| `collections_any_match(lst, pred)` | `true` if any element passes |
| `collections_all_match(lst, pred)` | `true` if all pass; **vacuously true on `[]`** |

### Higher-order

| Function | Behaviour |
| :--- | :--- |
| `collections_flat_map(lst, fn)` | Concatenate `fn(x)` for each `x` — `fn` must return a list |
| `collections_zip_with(a, b, fn)` | Element-wise `fn(p)` over zipped pairs; **truncates to the shorter input** (Python `zip` semantics) |
| `collections_group_by(lst, key_fn)` | Map from `key_fn(x)` → list of `x` with that key |
| `collections_partition(lst, pred)` | `[matches, non_matches]` — order preserved in both |

### Structuring

| Function | Behaviour |
| :--- | :--- |
| `collections_chunk(lst, size)` | List of `size`-length sublists; last chunk may be short; throws `ValueError` if `size <= 0` |
| `collections_interleave(a, b)` | Alternating `a[i], b[i]`; handles unequal lengths |
| `collections_enumerate_list(lst)` | `[[0, x0], [1, x1], …]` index-tagged pairs |

### Aggregates

| Function | Behaviour |
| :--- | :--- |
| `collections_foldl(lst, init, fn)` | `fn(acc, x)` left fold (delegates to `core.reduce`) |
| `collections_sum_list(lst)` | Sum as `float` |
| `collections_product(lst)` | Product as `float`; `[]` → `1.0` |
| `collections_max_item` / `min_item` | Extremum; throw `IndexError` on `[]` |
| `collections_range_list(start, end)` | `[start, end)` integers |

## 3. Pinned Vectors and Edge Cases

`tests/stdlib_collections_tutorial.ltl` pins ~35 expectations. The
corners worth memorising:

| Call | Result | Why |
| :--- | :--- | :--- |
| `take([1,2,3], 10)` | `[1,2,3]` | `slice_list` is Python `lst[0:n]` — clamps |
| `drop([1,2,3], 10)` | `[]` | same clamping |
| `zip_with([1,2,3],[10],f)` | `[f([1,10])]` | `zip` stops at the shorter list |
| `all_match([], p)` | `true` | vacuous truth — standard, but surprising |
| `index_of_item([3,1,3],3)` | `0` | first occurrence only |
| `partition` order | preserved | yes/no buckets keep input order |
| `product([])` | `1.0` | multiplicative identity |
| `chunk([], 3)` | `[]` | empty in, empty out |

Higher-order arguments are ordinary functions — pass a named `fn`, not
a lambda, when calling from module scope.

## 4. Running the Example

`examples/collections_tutorial.ltl` exercises all six groups on a
five-element list plus an evens list:

```shell
$ python -m lateralus_lang check examples/collections_tutorial.ltl
✓ examples/collections_tutorial.ltl: OK
$ python -m lateralus_lang check tests/stdlib_collections_tutorial.ltl
✓ tests/stdlib_collections_tutorial.ltl: OK
```

## 5. Going Further

- Reach for `bounded`-style guards before `head`/`last`/`max_item` on
  user input — they throw `IndexError`, they do not return nil.
- `group_by` keys are map keys: strings and ints work; lists do not.
- For lazy/streaming pipelines prefer `stdlib/iter.ltl` — collections
  functions are eager and allocate a fresh list per call.
