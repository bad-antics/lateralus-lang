# stdlib.algorithms in practice: one month of expenses in 40 lines

`stdlib/algorithms.ltl` is the module people reach for last and need first. It
holds the small, boring, load-bearing helpers - sorting, searching, windowing,
chunking, number theory, a couple of string tricks - and every one of them is a
pure function over lists and ints, so it is also the easiest module to test.

This tutorial takes one realistic job (a month of expense totals) and answers
three questions with nothing but this module: *what did we spend*, *are there
duplicates*, and *how did the rolling three-day spend move*. The companion
program is [`examples/algorithms_tutorial.ltl`](../examples/algorithms_tutorial.ltl)
and the pinned vectors are in
[`tests/stdlib_algorithms_tutorial.ltl`](../tests/stdlib_algorithms_tutorial.ltl).

```lateralus
import algorithms
```

## 1. Sort once, then ask rank questions

```lateralus
let raw = [42, 17, 93, 17, 8, 64, 51, 29, 36, 12]
let sorted = algorithms.merge_sort(raw)
println("sorted:        " + str(sorted))
```

```text
sorted:        [8, 12, 17, 17, 29, 36, 42, 51, 64, 93]
```

`merge_sort` returns a new list; `raw` is untouched, so you can print both the
input and the normalised order without copying first.

Once the list is sorted, `binary_search` answers "where is it" and "is it there
at all" with the same call:

```lateralus
println("index of 51:   " + str(algorithms.binary_search(sorted, 51)))
println("index of 50:   " + str(algorithms.binary_search(sorted, 50)))
```

```text
index of 51:   7
index of 50:   -1
```

`-1` is the miss value, so a lookup needs no separate `contains` pass - and the
bounds behave: the first element is index `0`, the last is `n - 1`, and an empty
list is always `-1`.

## 2. Duplicates, with the original order kept

```lateralus
let distinct = algorithms.unique(raw)
println("distinct:      " + str(distinct))
println("dupes removed: " + str(len(raw) - len(distinct)))
```

```text
distinct:      [42, 17, 93, 8, 64, 51, 29, 36, 12]
dupes removed: 1
```

This is the difference from "sort then dedupe": `unique` keeps first-seen order,
so the output still reads like the ledger it came from. The two `17`s collapse
to one and the list loses exactly one element.

## 3. Rolling windows

```lateralus
let windows = algorithms.sliding_window(sorted, 3)
```

`sliding_window(list, size)` returns `n - size + 1` windows, each a full slice:

```text
window 0:     [8, 12, 17] -> 37
window 1:     [12, 17, 17] -> 46
...
window 7:     [51, 64, 93] -> 208
```

The totals above are summed in the program itself (`window 0` -> `37`,
`window 7` -> `208`), because `sliding_window` gives you the windows and not the
aggregate - that split is deliberate: the same windows feed a sum, a max, or a
variance without a second traversal helper.

Two edges are worth knowing and are pinned in the tests:

- a window wider than the list returns **no** windows (`[]`), rather than a
  shorter window,
- `size = 0` is accepted and returns `n + 1` empty windows
  (`[1, 2, 3]` -> `[[], [], [], []]`). If you compute a size at runtime, guard it
  yourself; the pinned vector makes any future change here visible.

## 4. Batches for the ledger import

```lateralus
let batches = algorithms.chunk(sorted, 4)
println("batches:       " + str(batches))
```

```text
batches:       [[8, 12, 17, 17], [29, 36, 42, 51], [64, 93]]
```

The short final batch is kept as-is instead of being padded or dropped, which is
what an importer wants: 10 rows in, 10 rows out, three requests.

## 5. The reporting helpers

```lateralus
println("max at:        " + str(algorithms.find_max_index(sorted)))
println("min at:        " + str(algorithms.find_min_index(sorted)))
println("primes <= 30:  " + str(algorithms.primes_up_to(30)))
println("gcd(42, 56):   " + str(algorithms.gcd(42, 56)))
println("checksum:      " + str(algorithms.power_mod(7, 13, 1000)))
```

```text
max at:        9
min at:        0
primes <= 30:  [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
gcd(42, 56):   14
checksum:      407
```

`find_max_index` / `find_min_index` return positions, not values, so they
compose with the same list you sorted. `power_mod(base, exp, modulus)` computes
`base ^ exp mod modulus` without building the giant intermediate, which makes it
the cheap rolling checksum: `(7 ^ 13) mod 1000 = 407`.

## Two string helpers that bite

```lateralus
algorithms.count_occurrences("aaaa", "aa")   // 2, not 3
algorithms.is_palindrome("A man a plan")     // false
```

`count_occurrences` counts **non-overlapping** matches, so `"aa"` in `"aaaa"`
matches at offsets 0 and 2 only. `is_palindrome` compares the string as given -
no case folding, no whitespace stripping - so normalise before you ask.

## Pinned vectors

The test file pins every value in this tutorial, plus the degenerate cases:

| Test | What it pins |
| --- | --- |
| `test_merge_sort_pinned` | the 10-element sorted order above |
| `test_merge_sort_empty_and_single` | `[]` -> `[]`, `[7]` -> `[7]` |
| `test_merge_sort_stability_is_by_value_only` | duplicates keep their count |
| `test_binary_search_hit_miss_and_bounds` | `7`, `0`, `9`, `-1` |
| `test_binary_search_empty_list` | empty list misses |
| `test_unique_keeps_first_seen_order` | first-seen order, one dupe removed |
| `test_sliding_window_counts_and_totals` | 8 windows, `37` ... `208` |
| `test_sliding_window_degenerate_cases` | oversize -> `[]`, size 0 -> `n + 1` empties |
| `test_chunk_keeps_short_final_batch` | `[4, 4, 2]` batches, oversize -> one batch |
| `test_primes_gcd_lcm_and_power_mod` | primes <= 30, `gcd(0,5)=5`, `lcm(4,6)=12`, `407` |
| `test_count_occurrences_is_non_overlapping` | `2` for `"aa"` in `"aaaa"` |
| `test_caesar_and_palindrome_edges` | `"abc"+3 = "def"`, `"level"` yes, `"A man a plan"` no |

Run the program and the vectors:

```text
lateralus run  examples/algorithms_tutorial.ltl
lateralus check examples/algorithms_tutorial.ltl
lateralus check tests/stdlib_algorithms_tutorial.ltl
```

(`lateralus test` currently raises `AttributeError: 'CompileResult' object has no
attribute 'code'` on `main`; until that is fixed, the vectors can be run by
transpiling with `lateralus py` and calling the `test_*` functions, which is how
they were verified for this tutorial.)

## Takeaways

- Sort once, then use `binary_search` for membership: one traversal, two answers.
- `unique` preserves first-seen order; `merge_sort` + dedupe does not.
- `sliding_window` hands back windows, not aggregates - aggregate in your code.
- `power_mod` is the overflow-free checksum; `count_occurrences` is
  non-overlapping by contract.
- Guard the degenerate sizes yourself; the module accepts them and the vectors
  say exactly what it does with them.
