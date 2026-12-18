# stdlib.channel: buffered channels, backpressure, and pipelines

*Tutorial for `stdlib/channel.ltl` — CSP-style channels for Lateralus.
Every output below was produced by running the code with the repo
toolchain (v3.2.0); the pinned vectors live in
`tests/test_stdlib_channel.py`, and a runnable version of the whole
walkthrough is `examples/channel_tutorial.ltl`.*

A channel is a bounded FIFO queue with a close flag. Producers send,
consumers receive, and the capacity is where backpressure lives: when
the buffer is full, a non-blocking send tells you so instead of
silently growing memory.

> One naming note before we start: the multiplexing function is called
> `channel_select`, not `select` — `select` is a reserved keyword in
> the grammar, so a function with that name cannot even be declared.
> (This module previously did not parse at all under the current
> toolchain — map literals, slice syntax, `yield()`, and `clock_ms()`
> are not supported yet. The accompanying change rewrites those spots
> in the dialect the compiler accepts today, without changing the
> semantics described here.)

## A capacity-2 job queue

```lateralus
let jobs = channel_new(2)
println("send job 10: " + str(try_send(jobs, 10)))   // True
println("send job 20: " + str(try_send(jobs, 20)))   // True (full now)
println("send job 30: " + str(try_send(jobs, 30)))   // False: backpressure
println("pending:     " + str(pending(jobs)))         // 2
println("worker took: " + str(channel_recv(jobs)))    // 10 (FIFO)
println("send job 30: " + str(try_send(jobs, 30)))   // True (room again)
```

`try_send` never blocks: it returns `false` when the buffer is full
(or the channel is closed), which is exactly the signal a producer
needs to shed load, retry later, or spill to disk. `channel_send` is
the blocking variant — it busy-waits until there is room — and
`channel_recv` busy-waits until there is data. In a single-threaded
program, prefer the `try_*` pair plus your own scheduling; the
blocking pair only makes progress if another task is running.

## Closing: no new work, old work still drains

```lateralus
channel_close(jobs)
println("send job 40: " + str(try_send(jobs, 40)))   // False: closed
println("remaining:   " + str(drain(jobs)))           // [20, 30]
println("stats:       " + str(stats(jobs)))
// {'capacity': 2, 'pending': 0, 'sent': 3, 'received': 3, 'closed': True}
```

Close is a one-way door for producers only. Values already buffered
stay receivable, so the shutdown pattern is: close, then `drain`
(non-blocking, whatever is there now) or `collect` (wait until closed
*and* empty). Receiving from a closed, empty channel returns `none`
instead of blocking forever — that is your termination signal.

`stats` gives you capacity, pending, cumulative sent/received, and
the closed flag in one map — handy for a health endpoint.

## Select: first ready channel wins

```lateralus
let slow = channel_new(1)
let fast = channel_new(1)
try_send(fast, "ready")
let sel = channel_select([slow, fast])
println("selected:    " + str(sel["index"]) + " " + str(sel["value"]))
// selected:    1 ready
```

`channel_select` polls in order and returns a map with `index`,
`value`, and the `channel` itself. If every channel is closed and
empty it returns `none`. `select_timeout(channels, timeout_ms)` adds
a deadline and returns `none` on timeout — pinned in the tests with
an empty open channel and a 10 ms budget.

## Pipelines, fan-out, fan-in

The module ships three composition helpers. All of them run eagerly
to completion (they drain their input), so close the source first:

```lateralus
let src = channel_new(4)
channel_send(src, 1)
channel_send(src, 2)
channel_send(src, 3)
channel_close(src)
let doubled = pipeline(src, fn(x) { return x * 2 }, 4)
println("doubled:     " + str(collect(doubled)))      // [2, 4, 6]
```

- `pipeline(input, transform, capacity)` — map over a channel.
- `fan_out(source, n, capacity)` — round-robin into `n` worker
  channels. Feeding `[1, 2, 3, 4, 5]` to two workers gives
  `[1, 3, 5]` and `[2, 4]` (pinned).
- `fan_in(sources, capacity)` — merge many channels into one;
  `"a"` and `"b"` from two sources collect as `['a', 'b']` (pinned).

## Two quirks worth knowing

Honest edges, both pinned in `tests/test_stdlib_channel.py` so a
future fix has to update this page too:

1. **Unbuffered is not a rendezvous.** `unbuffered()` creates a
   capacity-0 channel and `is_full` on it is always `true`, but
   `try_send` still appends to the buffer — after one send,
   `pending` is `1`. Treat capacity 0 as "unbounded via try_send"
   until the semantics are tightened, or just use an explicit
   capacity.
2. **`drain` stops at `none`.** It loops on `try_recv` and breaks on
   `none`, so a channel holding `[1, none, 3]` drains as `[1]` and
   leaves the `3` buffered (`pending` stays `1`). If `none` is a
   legitimate payload for you, receive in a counted loop instead.

## Cheat sheet

| Function | Behaviour |
|---|---|
| `channel_new(cap)` / `unbuffered()` | create (cap 0 = unbuffered) |
| `channel_send(ch, v)` | blocking send, `false` if closed |
| `try_send(ch, v)` | non-blocking send, `false` if full/closed |
| `channel_recv(ch)` | blocking recv, `none` if closed+empty |
| `try_recv(ch)` | non-blocking recv, `none` if empty |
| `channel_close(ch)` / `is_closed(ch)` | close / check |
| `pending(ch)` / `has_data(ch)` / `is_full(ch)` | buffer inspection |
| `channel_select(chs)` / `select_timeout(chs, ms)` | multiplex |
| `pipeline` / `fan_out` / `fan_in` | composition (eager; close input first) |
| `drain(ch)` / `collect(ch)` | to list, now / until closed |
| `stats(ch)` | capacity/pending/sent/received/closed |

Run it yourself:

```bash
lateralus run examples/channel_tutorial.ltl
pytest tests/test_stdlib_channel.py
```

*Written for the recurring stdlib-tutorial micro-bounty (issue
#2011), AI-assisted and human-reviewed; every example above was
executed against `stdlib/channel.ltl` before publication.*
