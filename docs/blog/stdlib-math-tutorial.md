# Math Helpers in Lateralus: stdlib/math.ltl

## 1. Introduction

`stdlib/math.ltl` reimplements the everyday math library in pure
Lateralus — Newton-Raphson `sqrt`, Taylor-series `sin`/`cos`/`tan`,
an atanh-series `ln`, plus integer helpers (`gcd`, `is_prime`,
`fibonacci`) and float utilities. No FFI, no libm — everything runs in
the interpreter.

## 2. The `stdlib/math.ltl` API

| Group | Functions |
|---|---|
| Basics | `abs_val`, `sqrt`, `pow`, `floor`, `ceil`, `round_val`, `clamp`, `sign`, `lerp`, `hypot` |
| Integers | `factorial`, `gcd`, `lcm`, `is_prime`, `isqrt`, `fibonacci` |
| Trig | `sin`, `cos`, `tan`, `radians`, `degrees` |
| Logs | `ln`, `log2`, `log10` |

## 3. Implementation Notes & Pinned Vectors

- **`sqrt`** — Newton iteration; `sqrt(2)` ≈ `1.4142135624`.
- **`round_val(x) = floor(x + 0.5)`** — halves round toward `+inf`,
  *not* banker's rounding: `round_val(2.5)` → `3`,
  `round_val(-2.5)` → `-2`.
- **`pow(base, exp)`** — recursive; `exp < 0` returns `1.0 / pow(b,-e)`.
- **`sin`** — argument reduced mod `TAU` into `[-PI, PI]`, Taylor
  series to `1e-12`; `cos(x) = sin(PI/2 - x)`; `tan` throws
  `ValueError` near `PI/2`.
- **`ln`** — range-reduces `m` into `[0.5, 1.5]`, atanh series
  `2·Σ y^(2k+1)/(2k+1) + k·ln2`; `ln(0)`/negatives throw.
- **`is_prime`** — trial division to `sqrt`; `is_prime(2)` true,
  `is_prime(1)`/`0` false, `91` false (7×13).
- **`gcd`** — Euclid; `gcd(0,5)` → `5`. **`lcm`** = `a*b/gcd`.
- **`factorial(n<=1)`** → `1` (covers `0`, negatives).
- **`fibonacci`** — iterative; `fib(0)=0`, `fib(1)=1`, `fib(10)=55`.

## 4. Runnable Example

`examples/math_tutorial.ltl` exercises every group — run it with
`lateralus run examples/math_tutorial.ltl`.

## 5. Exercises

1. Implement `log_base(x, b)` via `ln`.
2. Write `is_perfect_square(n)` using `isqrt`.
3. Add `round_to(x, decimals)` using `pow`/`floor`.
4. Benchmark `sin` vs a lookup table for a waveform generator.
