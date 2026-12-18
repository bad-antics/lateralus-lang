# Batch Processing in Lateralus

`stdlib/async.ltl` is the concurrency toolbox: futures (`future_new` /
`future_then` / `future_get`), retry with backoff, deadlines, work queues,
an event emitter, memoization, and rate limiting. This tutorial starts with
the most immediately useful piece — `batch_process` — and pins its exact
slicing behaviour.

## `batch_process`: fixed-size slices, in order

`batch_process(items, batch_size, processor)` walks `items` in
`batch_size` steps, applies `processor` to each slice, and returns the list
of results **in input order**. The final slice is whatever remains — it is
never padded or dropped:

```lateralus
// 1..6 in batches of 4 -> [1+2+3+4, 5+6] = [10, 11]
let out = batch_process([1, 2, 3, 4, 5, 6], 4, sum_batch)
assert out == [10, 11]

// a batch_size larger than the list yields a single batch
assert batch_process([7, 7], 10, sum_batch) == [14]

// batch_size 1 degenerates to per-element mapping
assert batch_process([1, 2, 3], 1, sum_batch) == [1, 2, 3]
```

## Pinned vectors

`tests/stdlib_async_tutorial.ltl` pins all three cases — split with a
short tail, single oversized batch, and `batch_size == 1` — so the slicing
loop cannot drift silently.

## The rest of the module

Once the batching pattern is familiar, the same file's `work_queue_*`
functions apply it to task lists with per-task `ok`/`error` results, and
`emitter_on` / `emitter_emit` give synchronous publish–subscribe with a
pinned listener order. `future_then` chains onto resolved values the same
way `promise.then` does (see the promise tutorial).

## A note on running the example

The runner does not yet resolve `import async` (issue #260), so — following
`examples/spiral_ranking.ltl` — `examples/async_tutorial.ltl` inlines a
faithful mirror of `batch_process` with an attribution header.

```text
python -m lateralus_lang check tests/stdlib_async_tutorial.ltl
python -m lateralus_lang run examples/async_tutorial.ltl
```
