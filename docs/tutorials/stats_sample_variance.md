# Summarize a measurement sample with stdlib.stats

Averages can hide variation. This tutorial uses Lateralus's existing
`stdlib/stats.ltl` module to summarize eight measurements and scale a second
small series to the interval from zero to one. The example calls the module's
actual functions; it does not substitute Python's statistics implementation.

## Reproducible version

This tutorial was executed with the source and compiler at upstream commit
`74242b2ad2eab6ded08ee1775cb81c65a2002f30` in
[bad-antics/lateralus-lang](https://github.com/bad-antics/lateralus-lang/tree/74242b2ad2eab6ded08ee1775cb81c65a2002f30).
Use Python 3.10 or newer. No third-party Python packages are required.

The Python target at this commit does not automatically load an arbitrary
`stdlib.*` import's Lateralus source. The supplied runner therefore concatenates
the unchanged `stdlib/stats.ltl` file and the example into a temporary file,
then runs it through the real Lateralus CLI. It checks the module SHA-256
against the documented baseline and deletes the generated program afterwards.
It makes no network requests. No module-loading shim or compiler patch is used.
The compiler is resolved from the checkout passed to the runner; the module
hash check alone does not pin that compiler. The commit above is the compiler
version verified for this tutorial. A later
contribution commit can run the checks without requiring its HEAD to equal the
baseline; changes to compiler behavior still require fresh verification.

From the repository root after adding the accompanying files:

```sh
python3 tools/run_stats_tutorial.py
python3 -m unittest discover -s tests -p 'test_stats_tutorial.py' -v
```

When reviewing these files as a separate overlay before integration, identify
the external checkout explicitly:

```sh
python3 tools/run_stats_tutorial.py --repo /path/to/lateralus-lang
LATERALUS_TUTORIAL_REPO=/path/to/lateralus-lang python3 -m unittest discover -s tests -p 'test_stats_tutorial.py' -v
```

The runner writes no permanent generated programs or receipts by default. Use
`--receipt-dir /path/to/local-evidence` to save actual stdout and a sanitized
receipt for local review. Do not commit generated build files or local receipts.

## The runnable example

The complete program is in `examples/stats_sample_variance.ltl`:

```ltl
fn main() {
    let readings = [2, 4, 4, 4, 5, 5, 7, 9]
    println("mean=" + to_str(mean(readings)))
    println("sample_variance=" + to_str(variance(readings)))
    println("range=" + to_str(range_val(readings)))
    println("mode=" + to_str(mode(readings)))
    println("normalized=" + to_str(min_max_normalize([10, 15, 20])))
}
```

The pinned expected output is:

```text
mean=5.0
sample_variance=4.571428571428571
range=7
mode=4
normalized=[0.0, 0.5, 1.0]
```

`tests/fixtures/stats_sample_variance.stdout.txt` is the committed comparison
vector, verified against an actual CLI execution at the baseline. The runner
fails on a different output or nonzero process exit; it does not rewrite the
comparison vector from a new run.

## Interpret the results

The measurements sum to 40, so `mean(readings)` returns `40 / 8 = 5.0`.
Their squared deviations from five sum to 32. This module's `variance` computes
**sample variance**, dividing by `n - 1`: `32 / 7`, approximately 4.571429.
Dividing by eight would instead produce the population variance, 4.0. Choose
sample variance when these observations represent a sample from a larger
process. Variance has squared measurement units; the mean retains the original
units. The example preserves full output precision for a stable test vector.

`range_val` subtracts the smallest reading, two, from the largest, nine, giving
seven. `mode` returns four because it occurs three times. Ties use the first
value encountered: `mode([8, 7])` returns eight. Do not infer that every dataset
has one uniquely most frequent value.

Min-max normalization computes `(value - minimum) / (maximum - minimum)`.
For `[10, 15, 20]`, the results are `[0.0, 0.5, 1.0]`. It removes the original
scale and preserves order for these inputs. It does not make a distribution
normal, remove outliers, or imply a probability. These tested functions leave
the input list unchanged.

## Input boundaries and version limits

Validate the domain before summarizing user-supplied data. This example expects
a finite numeric sequence. At the pinned version:

- `mean([])`, `range_val([])`, and `mode([])` raise `ValueError`.
- `variance` requires at least two observations. Both an empty list and a
  singleton raise `ValueError`; a constant list of at least two values returns zero.
- `min_max_normalize` raises `ValueError` for constant data, including a
  singleton. Its implementation rejects ranges smaller than `1e-12`, so this
  rule also affects very small ranges.
- `min_max_normalize([])` currently raises `IndexError` because it reads the
  first element before checking the input. Guard empty input in a caller.
- NaN, infinity, mixed types, large-magnitude cancellation, and very large
  sequences are outside this tutorial's validated scope.

This tutorial intentionally covers the five executed functions. It does not
promise the rest of the module works at this pin. A separate exploratory call
to `stddev` raised `NameError` because the Python output referenced `math`
without binding that name. No compiler or stdlib changes are bundled to conceal
this limit.

## Verify a change

The native test program `tests/stdlib_stats_sample_variance.ltl` has ten
assertions for the reference vector, signed values, two-value sample variance,
constant data, singleton range, and mode tie order. The runner executes it
through the same actual CLI and requires the success line to match.

`tests/test_stats_tutorial.py` compiles the complete unchanged module using the
compiler from the supplied checkout and its Python target, then executes the
generated code. Its ten
unit tests cover the reference calculation, sample-versus-population variance,
empty and singleton errors, tie order, normalization of negative values, and
preservation of the normalization input. One test compares six datasets against
Python's independent
`statistics.variance` implementation, using a tolerance for floating-point
rounding. Another executes the ten native assertions through the CLI, so the
native program is covered by ordinary Python unittest discovery.

The computations of mean, variance, and range scan the input linearly. This
version's mode counts matches with nested loops, so it takes quadratic time.
Use this small deterministic example for understanding and regression checks;
benchmark separately before selecting it for large datasets.
