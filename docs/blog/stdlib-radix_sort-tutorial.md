# Radix Sort in Lateralus

`stdlib/radix_sort.ltl` sorts without comparisons: LSD byte passes
(`radix_sort_u32` =4 passes of `radix_pass`) over a counting-sort
skeleton, plus an MSD string variant.

## The fixed vectors

```lateralus
assert counting_sort([3, 1, 2, 1], 3) == [1, 1, 2, 3]
assert radix_sort_u32([5, 3, 8, 1, 99, 42]) == [1, 3, 5, 8, 42, 99]
assert radix_sort_u32([]) == []
```

Why4 passes?32 bits ÷8 =4 bytes — each pass stably buckets by one byte
(lowest first). `counting_sort(xs, k)` needs every `xs[i] <= k`.

## Pinned vectors

All pinned in `tests/stdlib_radix_sort_tutorial.ltl` (inline-mirror per
#260; `idiv` for byte shifts).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_radix_sort_tutorial.ltl
python -m lateralus_lang run examples/radix_sort_tutorial.ltl
```
