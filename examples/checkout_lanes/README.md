# Two checkout lanes, one FIFO line (#3151)

Python reference and Lateralus port for the recurring Python-port bounty in
[bad-antics/lateralus-lang#3151](https://github.com/bad-antics/lateralus-lang/issues/3151).

## Problem

One FIFO line feeds two checkout lanes. Arrivals are `(arrival_minute,
service_minutes)` pairs in queue order. Each arrival joins the lane that
becomes free first (ties -> lower lane index), starts at
`max(arrival, lane_free)` and occupies that lane for `service_minutes`.

Report: per-customer waits, total wait, longest wait, and closing time (the
moment the last customer finishes).

Pinned vector from the issue:

```
(0,6) (1,3) (2,4) (6,1) (6,3) (12,1)
waits: 0 0 2 0 1 0 -> total wait 3, longest wait 2, closing time 13
```

## Files

- `checkout_lanes.py` — ~50-line Python reference: `simulate(arrivals)` returns
  `(waits, total_wait, longest_wait, closing_time)`.
- `test_checkout_lanes.py` — 405 checks: 5 fixed cases plus 400 deterministic
  pseudo-random streams cross-checked against an independent minute-by-minute
  simulation (`oracle`).
- `checkout_lanes.ltl` — Lateralus port: `simulate(arrivals)` takes a flat
  list `[t0, s0, t1, s1, ...]` and returns `[total, longest, closing, waits]`,
  with 5 `@test` functions.

## Verification

```
$ python3 examples/checkout_lanes/checkout_lanes.py
arrivals=[(0, 6), (1, 3), (2, 4), (6, 1), (6, 3), (12, 1)] waits=[0, 0, 2, 0, 1, 0] total=3 longest=2 closing=13
...

$ python3 examples/checkout_lanes/test_checkout_lanes.py
OK: 405 checks passed (5 fixed + 400 oracle cross-checks)

$ lateralus check examples/checkout_lanes/checkout_lanes.ltl
✓ examples/checkout_lanes/checkout_lanes.ltl: OK

$ lateralus run examples/checkout_lanes/checkout_lanes.ltl
waits=[0, 0, 2, 0, 1, 0] total=3 longest=2 closing=13
busy waits=[0, 0, 9] total=9 longest=9 closing=11
```

All five `@test` functions were also called explicitly from a temporary
`main()` and executed with `lateralus run` — all assertions passed.

### Pre-existing toolchain limits observed (not caused by this example)

- `lateralus test <file>` crashes for every file tried
  (`AttributeError: 'CompileResult' object has no attribute 'code'`), so the
  `@test` functions are verified by calling them from `main()`.
- `lateralus c` emits `list` verbatim as a C type for `list`-annotated
  signatures (`error: unknown type name 'list'`), and generated C also leaves
  `len`/`print` undeclared. A C-backend wall-time number is therefore not
  available; the interpreter (`lateralus run`) is used instead. Same two
  limits were reported in #3144 (for #3082).

## Wall-time comparison (identical input stream)

20 000 deterministic arrivals (LCG `x = (x * 1103515245 + 12345) % 2^31`,
arrival step `x % 6`, service `1 + x % 7`, seed 20261227). Checksums were
compared **before** timing and match: `2079356937823` on both paths.

| Path | Time (20 000 arrivals) |
|---|---|
| Python `simulate` (CPython 3.x) | 0.0027 s |
| `lateralus run` (interpreter, includes ~0.27 s startup) | ~2.07 s |

Once the C backend handles `list` parameters and `len`, the intended
comparison is `lateralus c` -> `gcc -O2` vs CPython on this same stream.
