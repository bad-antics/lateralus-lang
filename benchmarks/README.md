# Lateralus Benchmarks

Cross-language micro-benchmarks comparing Lateralus against CPython and
Node.js on five canonical workloads, plus a **stdlib ingest** suite that
exercises the real-workload codec / hash / crypto / search / sort modules.

## Structure

    benchmarks/
      src/              Lateralus source (.ltl) — one per classic benchmark,
                        plus stdlib_suite.ltl (driver for the stdlib suite)
      reference/        Python + JavaScript reference implementations
      results/          results.json + results.md (classic suite, generated)
                        stdlib_results.md (stdlib suite, committed)
      run_benchmarks.py Harness

Each benchmark is implemented **three times** with the same algorithm,
same constants, and same expected output. The harness verifies that all
three backends produce byte-identical output before recording timings.

## Benchmarks

Classic suite (`--suite classic`):

| Name         | Workload                                   | Output  |
|--------------|--------------------------------------------|---------|
| fib          | naïve recursive Fibonacci(32)              | 2178309 |
| sieve        | Sieve of Eratosthenes up to 50,000         | 5133    |
| mandelbrot   | 150×100 grid, 255 max iterations           | 719122  |
| binary_trees | Allocate & traverse a depth-12 binary tree | 8191    |
| nbody        | 5-body gravitational sim, 5000 steps       | ≈ −14073.19 |

Stdlib ingest suite (`--suite stdlib`):

| Name           | Workload                                        | stdlib modules |
|----------------|-------------------------------------------------|----------------|
| xxhash64       | xxHash64 over 2 MiB                             | `stdlib/xxhash.ltl` |
| lz4            | LZ4 compress + decompress round-trip of 4 MiB   | `stdlib/lz4.ltl` |
| chacha20       | ChaCha20 encrypt 1 MiB                          | `stdlib/chacha20.ltl` |
| aho_corasick   | search 1,000 patterns in 1 MiB of text          | `stdlib/aho_corasick.ltl` |
| radix_sort_u32 | LSD radix sort of 100,000 u32 keys              | `stdlib/radix_sort.ltl` |

The stdlib benchmarks use the real modules from `stdlib/`: the harness
concatenates `xxhash`, `lz4`, `chacha20`, `aho_corasick` and `radix_sort`
into one combined source file (`benchmarks/build/stdlib_suite.ltl`),
namespacing each module's top-level definitions as `<module>_<fn>` (the
same convention as `tests/stdlib_spiral_wave_*.ltl`) so private helpers
such as `read_u32_le` do not collide. The driver in
`benchmarks/src/stdlib_suite.ltl` generates deterministic inputs and
prints one result line per benchmark; `reference/bench.py` and
`reference/bench.js` implement the same workloads in pure Python / JS.
The C99 backend is skipped for this suite because these modules are
list/dict/str based and outside the typed C codegen's subset.

## Running

    # both suites (default --suite all)
    python3 benchmarks/run_benchmarks.py --iters 5 --warmup 2

    # only the stdlib ingest suite
    python3 benchmarks/run_benchmarks.py --suite stdlib --iters 5 --warmup 2

    # a single benchmark
    python3 benchmarks/run_benchmarks.py --suite stdlib --filter lz4

Output is written to `benchmarks/results/results.json` +
`benchmarks/results/results.md` (classic) and
`benchmarks/results/stdlib_results.json` +
`benchmarks/results/stdlib_results.md` (stdlib).

## Methodology & Caveats

- **Wall time** measured via `time.perf_counter()` wrapping
  `subprocess.run` — includes interpreter startup.
- 2 warmup runs + 5 measured runs per backend; **median** reported.
- Lateralus has **two execution paths** in the harness:
  1. `lateralus run file.ltl` — tree-walking interpreter (correctness-first,
     pays ~200 ms compile-every-run startup cost).
  2. `lateralus c file.ltl && gcc -O2` — **native C99 binary**. Today this
     covers 4 of 5 benchmarks (`fib`, `sieve`, `mandelbrot`, `nbody`)
     end-to-end with byte-identical output to the interpreter and Node.js.
     The last one (`binary_trees`) uses `fn make(d) -> any` returning either
     an `int` sentinel or a `Tree` struct — `any`-typed returns with mixed
     primitive/struct variants aren't supported by the typed C codegen yet.
     It's skipped rather than faked.
- On the workloads the C99 backend covers today, Lateralus is currently
  **~60× faster than CPython** (fib), **~30× faster than CPython** (sieve
  and mandelbrot), **~40× faster than CPython** (nbody). Those numbers are
  with `gcc -O2` and no further tuning — LLVM IR + typed-IR specialisation
  are on the v4.0 roadmap.
- All results are reproducible; contributions welcome.

## Honest Results (current)

C99 codegen produces tiny native binaries (16 KB stripped) that handily
beat CPython on compute-bound workloads. The tree-walking interpreter
remains 100×+ slower — that is expected behaviour for a ~2k-line reference
implementation written in Python for clarity, not speed. The roadmap for
closing the remaining gap is:

1. **C backend parity** — close the three gaps above (list-rep, enums,
   list-literal typing) so all five benchmarks run through C99
2. **Compile-and-cache** for the interpreter path
   (`~/.lateralus/cache/*.pyc`) — kills startup overhead
3. **IR-level const-folding & dead-code elim** — already partial in `lateralus_lang.ir`
4. **LLVM backend** — direct SSA, register allocation, full opt pipeline
5. **Typed-IR specialisation** for `int`/`float` hot loops

See [`results/results.md`](./results/results.md) for the latest classic table
and [`results/stdlib_results.md`](./results/stdlib_results.md) for the stdlib
ingest suite (xxhash64 / lz4 / chacha20 / aho_corasick / radix_sort_u32).
