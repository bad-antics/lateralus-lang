# Offline Range Sums Port (Python -> Lateralus)

Answers half-open range-sum queries `[l, r)` over a bounded integer array
using the offline prefix-sum algorithm: build `prefix[0..n]` once in
`O(n)`, then answer each query in `O(1)` via `prefix[r] - prefix[l]`.
Ported per the recurring `$25` Python-to-Lateralus port micro-bounty in
`BOUNTIES.md` (issue
[bad-antics/lateralus-lang#1846](https://github.com/bad-antics/lateralus-lang/issues/1846)).

## Files

- `offline_range_sums.py` — ~75-line Python reference.
- `offline_range_sums.ltl` — Lateralus port of the same algorithm.

## Worked Example (From the Issue)

For `values = [-3, 7, 0, 5, -2]`:

| Range | Sum |
|---|---:|
| `[0,5)` | `7` |
| `[1,4)` | `12` |
| `[2,2)` | `0` |
| `[4,5)` | `-2` |

Both implementations also cover an empty array, a repeated query, and
invalid bounds (`l < 0`, `l > r`, `r > n`), which are rejected by
`is_valid_range(n, l, r)` rather than indexed.

## Known `lateralus c` Backend Gaps Worked Around Here

The C backend (`lateralus_lang/codegen/c.py`) has two gaps that shaped
how the `.ltl` port is written (both outside this program's scope —
see the issue's "Compiler or stdlib repairs outside this program would
need separate agreement"):

1. **No C type for a `list` crossing a function boundary or grown with
   `push()`.** `_TYPE_MAP` has no entry for `list`, so an annotated
   `list` parameter/return type emits the literal (invalid) C type name
   `list`, and an *unannotated* one defaults to the boxed `ltl_value_t`,
   which doesn't match the raw `ltl_list_t*` produced by `push()`.
   Only a fixed-size literal list of scalars (e.g. `[0, 0, 0]`) gets the
   "typed C array" fast path and lowers to a real native array. The
   `.ltl` port therefore declares `prefix` as a literal of `n + 1`
   zeros and fills it with index assignment (`prefix[i] = total`)
   instead of `push()`, and keeps it function-local instead of passing
   it to a helper.
2. **A negative literal inside a list literal isn't boxed correctly**
   (consistent with the separately filed
   [bad-antics/lateralus-lang#243](https://github.com/bad-antics/lateralus-lang/issues/243),
   unary-minus codegen). `[-3, 7, 0, 5, -2]` fails to compile under
   `lateralus c`; the port instead writes `[0, 7, 0, 5, 0]` and patches
   the two negative entries in with index assignment (`values[0] = -3`).

Neither workaround changes the algorithm or the results — both are
pure source-level ways to stay inside the C backend's working subset.
`lateralus check` and `lateralus run` (the interpreter) have neither
limitation and accept list parameters, `push()`, and negative list
literals directly.

One cosmetic difference remains: the C backend's `bool`-to-string
output is lowercase (`false`/`true`), while the Python reference and
the Lateralus interpreter print `False`/`True`. This is a formatting
difference only — the boolean values themselves agree everywhere.

## Running

```bash
# Python reference
python3 examples/ports/offline_range_sums/offline_range_sums.py demo
python3 examples/ports/offline_range_sums/offline_range_sums.py 50000 50000

# Lateralus interpreter (same program, both the worked example and the
# n=50000, q=50000 benchmark workload are baked into main())
python3 -m lateralus_lang run examples/ports/offline_range_sums/offline_range_sums.ltl

# Native build via the C backend
python3 -m lateralus_lang c examples/ports/offline_range_sums/offline_range_sums.ltl -o /tmp/ors.c
gcc -O3 /tmp/ors.c -lm -o /tmp/ors
/tmp/ors
```

## Correctness Parity

For `n=50000, q=50000` (deterministic values and queries, see the
generators in both source files), all three — the Python reference,
the Lateralus interpreter, and the native binary — agree exactly:

```
n=50000 q=50000 checksum=-65064 errors=7143
```

`errors` counts queries that landed on deliberately invalid bounds
(every 7th generated query swaps `l` and `r`, making `l > r` whenever
they weren't already equal); those are rejected by `is_valid_range`
and excluded from `checksum`. All generated values stay in
`[-1000, 1000]` and the running total stays in the low hundred
thousands, both far inside the signed 64-bit range.

## Benchmark (`n=50000, q=50000`, 2 warm-up + 5 measured runs, median)

Measured on Linux x86_64, CPython 3.14.4, GCC 15.2.0 (`-O3`), wall
time per process excluding compilation:

| Implementation | Command | Median | Speedup |
|---|---|---:|---:|
| CPython 3.14.4 | `python3 offline_range_sums.py 50000 50000` | 52.993 ms | 1.0x |
| Lateralus -> C99 (`gcc -O3`) | `/tmp/ors` (compiled binary) | 0.920 ms | 57.6x |

Reproduce with:

```bash
python3 -m lateralus_lang c examples/ports/offline_range_sums/offline_range_sums.ltl -o /tmp/ors.c
gcc -O3 /tmp/ors.c -lm -o /tmp/ors
python3 - <<'PY'
import subprocess, time
def bench(cmd, warmup=2, runs=5):
    for _ in range(warmup):
        subprocess.run(cmd, capture_output=True, check=True)
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        subprocess.run(cmd, capture_output=True, check=True)
        times.append(time.perf_counter() - t0)
    times.sort()
    return times[len(times) // 2]
py = bench(["python3", "examples/ports/offline_range_sums/offline_range_sums.py", "50000", "50000"])
native = bench(["/tmp/ors"])
print(f"python={py*1000:.3f}ms native={native*1000:.3f}ms speedup={py/native:.2f}x")
PY
```
