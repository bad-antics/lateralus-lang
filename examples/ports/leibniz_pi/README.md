# Port: Leibniz series pi (Python -> Lateralus)

An idiomatic ~50-line Python program and its Lateralus port, added
under the recurring $25 bounty in `BOUNTIES.md` ("port any idiomatic
50-line Python/Go/Rust program to Lateralus (must compile with
`lateralus c` and beat the original on wall time)").

## Why this program

- Compute-bound (20,000,000 series terms by default), scalar-only,
  no I/O or network: a compiled C99 port beats CPython wall time on
  identical inputs by a wide margin.
- Not a duplicate: `benchmarks/` covers fib, sieve, mandelbrot,
  binary_trees, and nbody; `examples/rosetta/` covers caesar,
  fizzbuzz, huffman, json_mini, knapsack, levenshtein, luhn,
  nqueens, roman, sieve, and topological_sort. No Leibniz/Gregory
  series (or any pi-series) program exists anywhere in the repo,
  and no open `[bounty] Python port` claim covers it (re-checked
  2026-12-27; see the submission's collision evidence).
- Integer fixed-point output makes byte-identical cross-language
  matching robust (no float-formatting or last-ulp dependence).

## Spec (identical in both implementations)

- Series: pi = 4 * sum_{k=0}^{N-1} (-1)^k / (2k + 1).
- Fixed point: SCALE = 10^15. Term k contributes the signed integer
  `(-1)^k * (SCALE // (2k + 1))`; signed terms are summed in
  integers into `total`; output is `pi_micro = 4 * total // 10^9`
  (pi scaled by 10^6). Float summation is avoided deliberately:
  alternating float sums can differ in the last ulp across
  backends, integer sums cannot.
- Output, byte-for-byte in both:

  ```
  terms=<n>
  pi_micro=<n>
  ```

- Defaults: terms = 20,000,000. (50,000,000 was measured and
  rejected: ~9-10 s in CPython and ~0.1 s compiled, outside the
  target band on both sides.) The Python reference also accepts
  `--terms`; the Lateralus port hard-codes the default like the
  programs in `benchmarks/src/`.
- Accuracy: the Leibniz error is ~4/(2N), about 5*10^-8 at the
  default N, so pi_micro floors to 3141592 (true pi is
  3141592.65... in micro-units). Per-term truncation at SCALE =
  10^15 contributes far less than one micro-unit.

## Build and run

Python reference:

```
python3 examples/ports/leibniz_pi/leibniz_pi.py
# terms=20000000
# pi_micro=3141592
```

Lateralus port (the `lateralus c` step needs the package installed,
e.g. `pip install -e .`; in a source checkout without installation,
`python3 -m lateralus_lang c ...` is the same CLI entry point):

```
lateralus c examples/ports/leibniz_pi/leibniz_pi.ltl -o leibniz_pi.c
gcc -O2 -std=c99 -o leibniz_pi leibniz_pi.c -lm
./leibniz_pi
# terms=20000000
# pi_micro=3141592
```

The interpreter path agrees (`lateralus run ...`).

## Timing (this machine, medians of 7 runs, 1 warmup)

Wall time via `time.perf_counter()` around `subprocess.run` (process
startup included), same default inputs, AMD Ryzen 9 5900HS,
CPython 3.14.10, gcc 16.2.1 -O2. Raw samples were recorded with
the submission.

| Implementation      | Median wall time |
|---------------------|------------------|
| CPython reference   | 3.728 s          |
| Lateralus -> C99    | 0.047 s          |

Median speedup: ~79x. Outputs byte-identical.

## Port notes (C-backend quirks worked around)

- `"terms=" + str(terms)` does not compile through the C backend
  (the codegen double-wraps the conversion); `(terms as str)`
  works in both the interpreter and C backends and is used here.
- There is no working `//` operator (it is treated as a comment).
  `/` is float division in the interpreter but integer division in
  C99 codegen, so the port uses `int(a / b)` with an `int`
  annotation, which truncates toward zero in every backend --
  equal to the Python reference's `//` for these non-negative
  values. SCALE = 10^15 (not 10^18) also keeps `int(SCALE / den)`
  exact even through the interpreter's float path: every quotient
  is then < 2^53 with a correctly-rounded division error far
  below the smallest fractional part, verified empirically at the
  default N and the pinned vectors.
- int64 headroom: `total` stays below ~7.9*10^14 and
  `4 * total < 4 * 10^15 < 2^63`, so no intermediate overflows a
  signed 64-bit integer in the C backend.
