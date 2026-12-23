# Mandelbrot escape-time checksum — Python port

A $25 recurring Python-port micro-bounty (BOUNTIES.md), claimed in
issue #2575.

## What it computes

Over a 400×400 grid on x ∈ [-2.5, 1.0], y ∈ [-1.25, 1.25], with a
1000-iteration cap, each point's escape count is the number of
z ← z² + c steps before |z|² > 4 (or 1000 if it never escapes).
Both programs print two integers:

- the sum of escape counts over all 160,000 points;
- the number of interior (non-escaping) points.

Because Lateralus `float` is C `double` and the port mirrors the
Python arithmetic operation for operation, the outputs must be
identical — and they are:

```
28258218
27505
```

## Grid convention

"400×400 grid on x ∈ [-2.5, 1.0]" is read as 400 points on the
closed interval, endpoints included: the step is 3.5/399 (2.5/399
for y), so `px = 399` samples `x = 1.0` exactly and `py = 399`
samples `y = 1.25`. A half-open `px/400` sampling would cover
[-2.5, 1.0) instead and stop at x = 0.99125, never sampling the
right/top edges; it also yields a different checksum
(28408623 / 27643), because it is a different set of points. The
closed-interval notation in the claim is why the inclusive
convention is used here, and the test suite pins it
(`test_grid_samples_closed_interval_endpoints`).

## Files

- `mandelbrot.py` — idiomatic Python reference (~45 lines)
- `mandelbrot.ltl` — Lateralus port (scalar float math only)
- `../../tests/test_mandelbrot_port.py` — known-point vectors, a
  closed-interval endpoint test, an independent small-grid
  recomputation, a Python-vs-Lateralus identical-output test on a
  40×40 grid, and a pinned-vector test that transpiles the port
  with `lateralus c`, compiles it with `cc -O2`, and checks the
  full-grid checksum

## Build and run

```sh
python3 mandelbrot.py
lateralus c mandelbrot.ltl -o mandelbrot.c && cc -O2 -o mandelbrot mandelbrot.c && ./mandelbrot
```

## Benchmark

Median of 5 interleaved runs on the full grid, same machine
(re-run 2026-12-20; absolute times vary with machine load — an
earlier run the same day on a busier VM measured 45.09 s vs
1.21 s — the checksum does not):

| Implementation | Median wall time |
|---|---|
| CPython (`mandelbrot.py`) | 5.98 s |
| Lateralus → C (`cc -O2`) | 0.20 s |

**30.2× faster**, with byte-identical output (`28258218` /
`27505`) on every run. Individual runs: Python
5.54 / 5.98 / 6.23 / 5.45 / 8.14 s; Lateralus
0.17 / 0.20 / 0.20 / 0.15 / 0.29 s.
