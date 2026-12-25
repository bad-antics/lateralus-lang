# Bresenham's line algorithm

An integer-only line rasteriser, ported to Lateralus.

Bresenham's algorithm draws the line between two integer points using
nothing but integer arithmetic — no floating point, no division. The
1965 formulation keeps an integer error term `D = 2*dy - dx` and steps
it, so every pixel decision is exact. It is still the basis of most
modern rasterisers.

The algorithm is a good exercise for a low-level language: it is
integer-only, so there is no rounding mode to argue about, and its
output is exactly checkable — two independent implementations can be
compared byte for byte.

Reference: Bresenham, "Algorithm for computer control of a digital
plotter", IBM Systems Journal, 4(1), 1965.

## What's here

| File | Purpose |
|---|---|
| `examples/bresenham.ltl` | The port, with generated `@test` blocks |
| `reference/bresenham.py` | CPython reference, mirroring the `.ltl` source |
| `reference/gen_vectors.py` | Produces `vectors.txt` from the reference |
| `reference/gen_ltl_tests.py` | Expands `vectors.txt` into the `@test` blocks |
| `reference/verify_bresenham.py` | Checks the defining property of a rasterisation, not just agreement with another implementation |
| `crosscheck.py` | Python reference vs. the ported `.ltl`, case by case |
| `bench-all-backends.py` | Python reference vs. the Python, JavaScript and C backends |
| `vectors.txt` | The pinned vectors (generated) |

## Verification

Every expected value is **machine-generated**, never written by hand.
The reference implementation is checked three ways:

1. **Agreement with an independent implementation.** `brute_force_line`
   works column by column and rounds by distance; `bresenham` works
   with an accumulated integer error term. They share no code and no
   logic.

2. **The defining property of the rasterisation.** For every pixel the
   algorithm emits, that pixel is the one closest to the ideal line in
   its column — and the set of emitted pixels is exactly the set of
   pixels the ideal line passes through. `verify_bresenham.py` checks
   this over 517 cases, including 300 random ones:

   ```
   517/517 个用例通过全部数学性质检查
   OK Bresenham 实现满足光栅化的全部定义性质
   ```

   This matters because two different implementations can agree and
   both be wrong. Checking the property instead of the agreement
   removes that possibility.

3. **The structural invariants.** Both endpoints are present, no pixel
   is emitted twice, there is exactly one pixel per step along the
   dominant axis, every step is 8-connected, and the pixel sequence is
   monotonic in the dominant axis.

The cross-language check compares the Python reference and the ported
`.ltl` case by case:

```
共对拍 300 个随机用例,不一致 0 个
Python 参考实现与 Lateralus 移植版逐位一致 ✓
```

### A note on ties

When the ideal line passes exactly between two pixels, different
Bresenham formulations break the tie differently. The classic form
(`err = dx - dy`, with two independent `if`s) keeps the previous
column's `y`. The independent reference implements the same rule,
because without it roughly one random case in five reports a spurious
mismatch — which is how the rule was found.

## Backends

The example runs on all three backends and produces the same output:

| Backend | Status |
|---|---|
| Python | ✅ |
| JavaScript | ✅ (needs [#2769](https://github.com/bad-antics/lateralus-lang/pull/2769)) |
| C | ✅ (needs [#2770](https://github.com/bad-antics/lateralus-lang/pull/2770)) |

The two upstream PRs are needed because the example exercises exactly
the parts of each backend that were broken:

- **JavaScript**: `xs + [y]` was emitted as JavaScript's `+`, which
  concatenates arrays into a string. The example therefore cannot build
  a list of pixels on that backend until `+` is given list semantics.
- **C**: `str(x)` was emitted inside a bare `println(...)`, `len(x)` did
  not exist, `s[i]` indexed into the list layout instead of the string
  layout, and the test assertions were missing from the preamble — so a
  program with `@test` blocks did not compile at all.

### Why the result is a string, not a list

`bresenham_pairs` returns the pixels as `"x,y;x,y;..."` and
`bresenham_count` returns how many there are. Both are scalars, and
scalars behave identically on all three backends.

Returning a list would be more natural, but it is not portable today:
the list literal path differs between backends, and `str()` formats a
list differently on each one (`[0, 1, 2]` versus `0,1,2`), so a pinned
value would need a backend-specific expectation. The string form keeps
the example honest about what it can claim.

## Performance

Input: three long lines (4 096, 512 and 2 048 pixels). Fastest of five
runs per implementation. Each implementation runs as a self-contained
script, and the empty-script baseline of the same language is
subtracted; the C binary has no startup cost, so nothing is subtracted
there.

| Implementation | pure compute | vs Python |
|---|---:|---:|
| Python reference | 16.23 ms | 1× |
| Lateralus → JavaScript | 13.72 ms | 0.85× |
| Lateralus → C | 399.25 ms | 24.6× |
| Lateralus → Python | 460.74 ms | 28.4× |

All four produce the same checksum (`61105630`).

The C backend being slower than the JavaScript one is worth explaining,
because it is not what the numbers for a compiled language usually look
like. The cause is the string representation: `ltl_str_concat`
allocates a new buffer and copies both operands, so building a string
one character at a time is quadratic in the length of the result. For a
4 096-pixel line that is roughly 80 MB of `memcpy`. The JavaScript
backend is fast for the same reason it usually is — V8 represents
strings as ropes, so the concatenation is not a copy.

The algorithmic content of Bresenham is a handful of integer
operations per pixel; none of it is what is being measured here. A
version that accumulated the pixels in a list and joined them once would
show the C backend's real speed, and that is the shape the example would
take if the list handling were portable across all three backends.

## Backend notes

Two things about Lateralus had to be worked around, and both are worth
knowing before writing anything similar:

- **There is no usable list append.** `x = x + [y]` rebinds the local
  name on the Python backend (it does not mutate the caller's list),
  and on the JavaScript backend it was string concatenation. The
  example therefore accumulates into a string.

- **String slicing is not available in the source language.** `p[0:i]`
  is a parse error, and the JavaScript backend has no `slice`
  function, so the helpers that pull a coordinate out of a pair parse
  the string character by character.

- **`/` is floating-point division.** `8 / 2` is `4.0`, not `4`. A
  repeated-halving loop written as `e = e / 2` never reaches zero and
  runs forever; integer division has to be written `int(e / 2)`.

The example carries explicit type annotations on its local variables.
They are not needed by the Python or JavaScript backends, but they let
the C backend infer the right types for variables that are reassigned,
and they document the algorithm's types without being decorative.

## Running it

```console
$ lateralus run examples/bresenham.ltl
(0,0) -> (9,4)
0,0;1,0;2,1;3,1;4,2;5,2;6,3;7,3;8,4;9,4

(0,0) -> (4,9)
0,0;0,1;1,2;1,3;2,4;2,5;3,6;3,7;4,8;4,9
...

$ lateralus test examples/bresenham.ltl
  OK  test_pinned_vectors
  OK  test_structural_properties
  2 passed  0 failed

$ lateralus c examples/bresenham.ltl -o bresenham.c
$ gcc -O2 -std=c99 -o bresenham bresenham.c -lm
$ ./bresenham
```

## Wall time against the original

```
Python reference (the original)        40.77 ms    1.00x
Lateralus -> Python                   445.30 ms   10.92x
Lateralus -> JavaScript               134.24 ms    3.29x
Lateralus -> C                         11.71 ms    0.29x   BEATS

all four outputs identical: True
C compiles with gcc -O2 -std=c99: True
```

The original is the Python implementation this was ported from, in
`reference/bresenham.py`.

**Method.** Median of 9 runs after 2 warmups. The output goes to a
file rather than a pipe — a pipe makes every implementation I/O-bound
and hides the difference between them. Compilation is excluded; process
startup and output are included. Line endings are normalised before the
outputs are compared, because the Python backend emits CRLF on Windows
and the others emit LF. Host: Windows 11, gcc 16.2.0, Node 24.21.0,
CPython 3.12.14.

### Why the pixels are streamed

The first version of the port accumulated every pixel into one string
and printed it at the end. That is quadratic: `ltl_str_concat`
allocates and copies everything to the left of the join, so building
one string out of 10240 pixels costs 415.80 ms where the original
Python takes 53.74 ms.

Rasterising is a streaming operation, so the port now prints each
pixel as it produces it and never holds more than one at a time. That
is where the C backend's speed shows: 11.71 ms.

For the record, the same algorithm on the same workload, measured with
no output at all:

```
                        Python      Lateralus->C
accumulate a string     53.74 ms    415.80 ms
only an integer         4.74 ms      9.15 ms
```

The integer-only version is the algorithm's own cost. The difference
between the two rows is entirely the string building.

### One thing that had to change to get there

`print` is not implemented consistently across the backends: the Python
backend ends the line, the C backend does not, and the JavaScript
backend does not implement it at all. Only `println` behaves the same
in all three, so the streaming version prints one pixel per line.

That looks like a real defect rather than a deliberate difference, so
it is reported separately upstream. The port does not depend on the
fix either way.
