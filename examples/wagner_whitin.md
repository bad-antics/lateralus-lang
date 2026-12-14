# Wagner–Whitin lot sizing

The paired Python and Lateralus examples solve the uncapacitated lot-sizing
problem with fixed order setup cost and per-unit daily holding cost. Prefix
sums make each candidate order interval O(1), so the dynamic program takes
O(n²) time and O(n) space.

For an order placed on day `start` to cover demand through day `end - 1`,
holding cost is:

```text
holding_cost * (prefix_weighted[end] - prefix_weighted[start]
                - start * (prefix_demand[end] - prefix_demand[start]))
```

Run the pinned examples and the Lateralus interpreter:

```sh
python examples/wagner_whitin.py
python -m lateralus_lang run examples/wagner_whitin.ltl
```

Transpile and compile the native C version:

```sh
python -m lateralus_lang c examples/wagner_whitin.ltl -o /tmp/wagner_whitin.c
gcc -O2 -std=c99 /tmp/wagner_whitin.c -lm -o /tmp/wagner_whitin
/tmp/wagner_whitin
```

The pinned three-day cases return 12 and 16. The deterministic benchmark uses
250 periods and repeats the solver 50 times; both versions return a checksum
of 56,750. Inputs must be non-negative and their prefix sums must fit the signed
64-bit integers used by the examples.

Reproduce the benchmark with Docker and the installed project Python environment:

```sh
python scripts/benchmark_wagner_whitin.py --trials 10 --warmups 2 --output results.json
```

The script transpiles the current port, then builds and measures both programs
inside the same offline `gcc:14` container. It validates every output, warms up
each implementation twice, and alternates execution order over ten trials.
Both measurements include process startup, imports and output capture; compilation,
Docker startup and output validation are outside the timed interval. No Python
dependencies are installed inside the container.

The checked-in `examples/wagner_whitin_benchmark.json` records all samples, medians,
compiler flags, Python/GCC versions, image ID and source hashes. That local run
measured median wall times of 3.91 ms native and 190.99 ms Python (48.9×).
This is one workload on one host; rerun the script to measure your environment.
For exact image reuse, tag the recorded Docker image ID as `gcc:14` before running.
The image must already be available locally; the runner never pulls an image.

Native regression tests compile and execute generated C, checking the pinned
outputs, the benchmark checksum, 43 oracle cases, and list reassignment:

```sh
LATERALUS_NATIVE_BACKEND=docker python -m pytest -q tests/test_wagner_native.py
```

In PowerShell, set `$env:LATERALUS_NATIVE_BACKEND='docker'` before invoking pytest.
Docker must already have a working daemon and the `gcc:14` image available.
Without an explicit backend, the tests prefer local GCC, then Docker.
An explicitly requested missing backend fails.

The C backend supports straight-line rebinding of an inferred local numeric list
to a different homogeneous numeric list. It rejects type-changing rebinds inside
control flow, list shadowing there, and mutations that change the element type
(including integer-list `/=`). These diagnostics prevent silent wrong results
through aliases. Arguments and return values must match explicit `list<T>` annotations.
