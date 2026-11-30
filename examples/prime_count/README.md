# Prime Counting Micro-Benchmark (Trial Division)

A pure Lateralus port of an idiomatic trial-division prime-counting program (`prime_count.py`), counting the number of primes below 1,000,000.

## Implementation Details

- **File**: `examples/prime_count/prime_count.ltl`
- **Algorithm**: Trial division up to $\sqrt{N}$
- **Target**: Compiles via `lateralus c` and links with `gcc -O2`

## Verification & Performance

- **Output**: Both Python and Lateralus implementations correctly print `78498` primes below 1,000,000.
- **Benchmark** (Median of 5 runs):
  - **CPython**: ~5.31s
  - **Lateralus (C99 backend + `gcc -O2`)**: ~0.253s
  - **Speedup**: ~21.0× faster on wall time.