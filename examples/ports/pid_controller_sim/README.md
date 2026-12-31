# Fixed-Point Discrete PID Controller Simulation (Python -> Lateralus Port)

Original ~50-line idiomatic Python program ported to Lateralus and compiled to
native C99 via `lateralus c`. Simulates three tuning profiles (200,000 ticks
each, 600,000 total ticks) of a damped second-order spring-mass-damper plant
with:

- Proportional-Integral-Derivative (PID) feedback control in milli-unit fixed point
- Actuator saturation clamping (`[-u_max, +u_max]`)
- Conditional-integration anti-windup (suspends integration while saturated unless error unwinds it)
- Periodic load disturbance pulses (`t % 5000 == 1200` and `t % 7500 == 3700`)
- Deterministic checksum folding final output, peak output, saturation count, last settling tick, and ITAE mod `1_000_000_007`

Pure 64-bit integer arithmetic with explicit truncation-toward-zero division
(`div_trunc` in Python matching C99 `/`) ensures bit-exact output parity across
Python, the Lateralus interpreter, and Lateralus C99.

## Build and Run

```bash
# Python reference
python examples/ports/pid_controller_sim/pid_controller_sim.py

# Lateralus C99 backend
python -m lateralus_lang c examples/ports/pid_controller_sim/pid_controller_sim.ltl -o pid_controller_sim.c
gcc -O2 -std=c99 pid_controller_sim.c -lm -o pid_controller_sim
./pid_controller_sim
```

Expected stdout (identical on Python and Lateralus C99):

```text
618965056 487904523 880976615
```

## Tests

```bash
# Lateralus test suite (interpreter)
python -m lateralus_lang run tests/port_pid_controller_sim.ltl

# Python unit tests + live C99 parity check
python -m unittest discover -s examples/ports/pid_controller_sim -v
```

## Benchmark (2 warmup, 7 measured runs)

Environment:
- Python 3.14.2
- gcc (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r8) 13.2.0 (`-O2 -std=c99 -lm`)
- lateralus-lang 3.2.0

| Implementation | Min (s) | Median (s) | Mean (s) | Max (s) | Output |
|---|---:|---:|---:|---:|---|
| Python 3.14.2 | 0.5047 | 0.5156 | 0.5208 | 0.5573 | `618965056 487904523 880976615` |
| Lateralus C99 (`gcc -O2`) | 0.0109 | 0.0117 | 0.0117 | 0.0125 | `618965056 487904523 880976615` |

Speedup: **44.0x** faster than Python (median wall time), bit-exact output.

## License

Original work contributed under the repository's MIT License.
