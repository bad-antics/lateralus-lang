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

## Files

- `mandelbrot.py` — idiomatic Python reference (~45 lines)
- `mandelbrot.ltl` — Lateralus port (scalar float math only)
- `../../tests/test_mandelbrot_port.py` — known-point vectors, an
  independent small-grid recomputation, and a pinned-vector test
  that transpiles the port with `lateralus c`, compiles it with
  `cc -O2`, and checks the full-grid checksum

## Build and run

```sh
python3 mandelbrot.py
lateralus c mandelbrot.ltl -o mandelbrot.c && cc -O2 -o mandelbrot mandelbrot.c && ./mandelbrot
```

## Benchmark

Median of 5 interleaved runs on the full grid, same machine
(2026-12-20; re-run to reproduce — absolute times vary by machine,
the checksum does not):

| Implementation | Median wall time |
|---|---|
| CPython (`mandelbrot.py`) | 45.09 s |
| Lateralus → C (`cc -O2`) | 1.21 s |

**37.3× faster**, with byte-identical output (`28258218` /
`27505`) on every run. Individual runs: Python
51.79 / 36.38 / 45.09 / 58.09 / 35.60 s; Lateralus
1.20 / 1.70 / 1.21 / 1.80 / 1.10 s.
