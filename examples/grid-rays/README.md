# Grid rays: a reproducible Python-to-Lateralus native port

This small integer-grid traversal workload is intended for an auditable port and
wall-time comparison. It calculates Bresenham paths, including both endpoints,
and sums a coordinate-dependent checksum. No answers are precomputed in the port.

- `reference.py`: the original 49-line, dependency-free Python program.
- `grid_rays.ltl`: the Lateralus port, compiled to C99 by the official toolchain.
- `verify.py`: independent known answers, differential checks, and paired timings.
- `results.json`: one recorded run, including every timing sample and source hashes.

Both standalone programs process 10,000 seeded rays and print exactly:

```text
887303730
```

## Reproduce

Requires Python 3.10+, a C99 compiler, and the pinned Lateralus 3.2.0 package.
From the repository root:

```sh
python3 -m venv /tmp/grid-rays-env
/tmp/grid-rays-env/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps -r examples/grid-rays/requirements.txt
python3 examples/grid-rays/verify.py --lateralus /tmp/grid-rays-env/bin/lateralus --build-dir /tmp/grid-rays-build
```

Use ordinary Python, without `-O` or `PYTHONOPTIMIZE`. Verification refuses
optimized mode because its checks must execute. Use `--cc clang` if needed.
The script leaves generated C, native binaries, vector inputs, command output,
and `verification.json` in the chosen build directory.

## Contracts and known answers

Coordinates are signed integers in `[-64, 63]`. The checksum contribution of a
visited point is `(x + 64) * 257 + y + 64`; accumulation is modulo 1,000,000,007.
The port uses signed 64-bit integers, so this bounded workload does not depend on
Python's arbitrary-precision arithmetic. The two error-based axis updates are
independent and use the same pre-update error value.

Direction matters on half-slope ties. For example, `(0,0)` to `(2,1)` visits
`(0,0), (1,1), (2,1)` and sums to 50309. Reversing the endpoints visits
`(2,1), (1,0), (0,0)` and sums to 50308. Reversal invariance is not assumed.

Each ray consumes four updates of the 16-bit generator
`state = (state * 25173 + 13849) % 65536`, starting at 7. Each coordinate is
`(state >> 9) - 64`, in `x0, y0, x1, y1` order. State continues between rays.

| Rays | Checksum |
| ---: | ---: |
| 0 | 0 |
| 1 | 1534923 |
| 10 | 6581568 |
| 100 | 97691550 |
| 1,000 | 951973118 |
| 10,000 | 887303730 |

The verifier checks 19 hand-calculated vectors, 900 native ray cases, eight
workload sizes, and 100 translation properties. Its ray oracle uses closed-form
coordinate sums and a greatest-common-divisor tie count, rather than copying
Bresenham's error recurrence. Native vector checks replace only `main`; the port
functions are unchanged. Official `lateralus test` is not used as evidence.

## Timing interpretation

Recorded on macOS arm64, Python 3.13.1, and Lateralus 3.2.0:

| Program | Median process wall time |
| --- | ---: |
| Python reference | 89.969 ms |
| Native C99 port | 5.907 ms |

The recorded process wall-time ratio is 15.23x; raw samples are in `results.json`.

The recorded comparison uses two warmups per program and nine measured runs per
program, alternating which runs first. Both child processes capture and validate
the same output. Compilation is excluded; process startup and stdout capture are
included. The reported ratio is a process wall-time ratio for this fixed workload,
not a measurement of isolated algorithm speed or a guarantee on other machines.

The MIT license applies to the original reference, port, and verification files.
