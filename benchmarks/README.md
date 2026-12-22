# Lateralus Benchmarks

Cross-language micro-benchmarks comparing Lateralus against CPython and
Node.js on five canonical workloads.

## Structure

    benchmarks/
      src/              Lateralus source (.ltl) — one per benchmark
      reference/        Python + JavaScript reference implementations
      results/          results.json + results.md (generated)
      run_benchmarks.py Harness

Each benchmark is implemented **three times** with the same algorithm,
same constants, and same expected output. The harness verifies that all
three backends produce byte-identical output before recording timings.

## Benchmarks

| Name         | Workload                                   | Output  |
|--------------|--------------------------------------------|---------|
| fib          | naïve recursive Fibonacci(32)              | 2178309 |
| sieve        | Sieve of Eratosthenes up to 50,000         | 5133    |
| mandelbrot   | 150×100 grid, 255 max iterations           | 719122  |
| binary_trees | Allocate & traverse a depth-12 binary tree | 8191    |
| nbody        | 5-body gravitational sim, 5000 steps       | ≈ −14073.19 |

## Running

    python3 benchmarks/run_benchmarks.py --iters 5 --warmup 2

Output is written to `benchmarks/results/results.json` and
`benchmarks/results/results.md`.

## stdlib suite

A second suite exercises the pure-Lateralus standard library
(`stdlib/xxhash.ltl`, `stdlib/lz4.ltl`, `stdlib/chacha20.ltl`,
`stdlib/aho_corasick.ltl`, `stdlib/radix_sort.ltl`). Each benchmark
sources its algorithm from the corresponding stdlib module, vendored
into a single self-contained file under `benchmarks/src/stdlib_*.ltl`
(the stdlib files themselves are untouched), with matching pure
reference implementations in `benchmarks/reference/bench.py` and
`bench.js`.

| Name                  | Workload                                        | Output |
|-----------------------|-------------------------------------------------|--------|
| stdlib_xxhash         | XXH64 over 2 MB deterministic data              | 17855526821832976496 (full 64-bit) |
| stdlib_lz4            | LZ4 block compress+decompress round-trip of 4 MB | 96725 (compressed size) |
| stdlib_chacha20       | ChaCha20 (RFC 8439) encrypt 1 MB                | 133832279 (ciphertext byte sum) |
| stdlib_aho_corasick   | 1,000 patterns over 1 MB of text                | 1000 (total hits, constructive) |
| stdlib_radix_sort     | radix_sort_u32 over 100,000 uint32 keys         | 14308384637489257472 (Σ(i+1)·a[i] mod 2⁶⁴) |

All inputs are generated from fixed-seed xorshift32 streams — no
system randomness, no third-party dependencies — so Python, Node.js
and Lateralus produce byte-identical outputs.

### Running the stdlib suite

    python3 benchmarks/run_benchmarks.py --suite stdlib --iters 3 --warmup 1

Results go to `benchmarks/results/stdlib_results.json` and
`benchmarks/results/stdlib_results.md`. The default suite remains
`core`, so running the harness without arguments behaves exactly as
before.

To cross-check just the Python and Node reference implementations:

    for b in stdlib_xxhash stdlib_lz4 stdlib_chacha20 stdlib_aho_corasick \
             stdlib_radix_sort; do
      diff <(python3 benchmarks/reference/bench.py $b) \
           <(node benchmarks/reference/bench.js $b) && echo "$b OK"
    done

Note: the C99 backend currently cannot unbox heap-list elements
(`ltl_value_t` → `int64_t`), so benchmarks that need runtime-sized
tables (`stdlib_lz4`, `stdlib_aho_corasick`, `stdlib_radix_sort`) are
skipped there rather than faked. `stdlib_xxhash` and
`stdlib_chacha20` are written list-free and run on all backends,
including C99, with identical output.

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

See [`results/results.md`](./results/results.md) for the latest table.
