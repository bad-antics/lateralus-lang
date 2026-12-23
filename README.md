# de Bruijn sequences — Lateralus port

A line-by-line Lateralus port of the **FKM construction** for the
lexicographically smallest de Bruijn sequence B(k, n), together with the
Python reference implementation it is measured against, machine-generated
pinned test vectors, a bit-for-bit cross-language checker, and a benchmark.

Claimed against the recurring `$25` *port any idiomatic 50-line Python/Go/Rust
program to Lateralus* bounty in [`BOUNTIES.md`][bo].

[bo]: https://github.com/bad-antics/lateralus-lang/blob/main/BOUNTIES.md

---

## What it is

A de Bruijn sequence B(k, n) over the alphabet `{0, …, k-1}` is a cyclic
sequence of length `k**n` in which every length-n word occurs **exactly
once** as a contiguous (wrapping) window.

The FKM construction (Fredricksen–Kessler–Maiorana, 1978) produces the
*lexicographically smallest* one directly, by concatenating the Lyndon
words whose lengths divide n:

```
B(k, n) = the concatenation, in lexicographic order, of all Lyndon
          words of length dividing n over the alphabet
```

```
fn de_bruijn(k: int, n: int) -> str   // the sequence, as digits
fn is_de_bruijn(seq: str, k: int, n: int) -> bool
```

| | |
|---|---|
| `B(2, 1)` | `01` |
| `B(2, 2)` | `0011` |
| `B(2, 3)` | `00010111` |
| `B(2, 4)` | `0000100110101111` |
| `B(3, 2)` | `001021122` |
| `B(3, 3)` | `000100201101202102211121222` |

## Layout

| Path | What it is |
|---|---|
| `examples/debruijn.ltl` | The Lateralus implementation (the deliverable) |
| `reference/debruijn.py` | Python reference implementation, ~50 lines |
| `reference/gen_vectors.py` | Generates `vectors.txt` / `vectors.tsv` |
| `reference/gen_ltl_tests.py` | Generates the `@test` block in the `.ltl` from `vectors.txt` |
| `vectors.txt` | 9 pinned vectors (k, n → expected sequence) |
| `vectors.tsv` | The same, for machine consumption |
| `crosscheck.py` | Bit-for-bit check: Python vs Lateralus on random (k, n) |
| `bench.py` | Benchmark with the startup-overhead correction described below |
| `verify-all.py` | Runs every check in one go |
| `preflight.py` | Release checklist (file hygiene, upstream run, consistency) |

## Verification

```
python verify-all.py /path/to/lateralus-checkout
```

`verify-all.py` works on an unmodified checkout: it runs the `@test` block
through `lateralus test` when that command works, and independently checks
the same assertions by other means.

> **Note.** `lateralus test` currently fails on an unmodified checkout — it
> reads a `CompileResult.code` attribute that does not exist (upstream issue
> #2696 has the details). That is a pre-existing defect in the toolchain, not
> something this example depends on.

## Three things that had to be got right

### 1. The expected values are machine-generated, not hand-written

The reference computes each expected sequence with the FKM generator and
then checks it three independent ways:

* `is_de_bruijn` — every length-n window occurs exactly once. This is the
  definition, so it is the check that matters.
* the zero prefix — the lexicographically smallest sequence must start with
  n-1 zeros, or a smaller rotation would exist.
* exhaustive search — where the candidate space is small enough
  (`k**(k**n) <= 200000`), the sequence is compared against the first
  de Bruijn sequence found by enumerating every sequence in lexicographic
  order.

That last check is what pins the *lexicographically smallest* property
rather than just "a" de Bruijn sequence.

The candidate-space limit is 200 000, not more, because exhaustive search
enumerates `k**(k**n)` sequences and stops at the first hit — and the
lexicographically smallest de Bruijn sequence sits far into that space.
`B(2,4)` takes ~34 ms; `B(2,5)` is 2³² candidates and does not finish.

`reference/gen_ltl_tests.py` then emits the `@test` block from the vector
file, so the Lateralus side asserts exactly the same facts.

### 2. The cross-check compares random inputs, not just the pinned ones

`crosscheck.py` generates random (k, n) pairs — k in 2…4, n in 1…6 — asks
both implementations for the sequence, and compares:

```
共对拍 72 个随机用例,不一致 0 个
Python 参考实现与 Lateralus 移植版逐位一致 ✓
```

### 3. Backend compatibility — measured, not assumed

This example is verified on **both** backends, and the JavaScript backend
now produces byte-identical output.

Getting it to work on both turned up a set of real differences between
them, so the measurements are recorded here rather than left implicit.

The blocker was the working array `a`, which the FKM recursion mutates in
place (`a[t] = a[t - p]`). Every way of building a mutable list was tried:

| Construction | Python backend | JavaScript backend |
|---|---|---|
| `a = a + [0]` in a loop | ✅ works | ✅ works — *was* ❌ string concatenation, fixed upstream in #2769 |
| `range(0, n)` | ❌ immutable `range` object — `TypeError: 'range' object does not support item assignment` | ✅ mutable array, but **inclusive** of the upper bound |
| `slice_list(range(0, n), 0, n)` | ❌ still a `range` object | ✅ — *was* ❌ `ReferenceError: slice_list is not defined`, fixed upstream in #2769 |
| `list(range(0, n))` | ✅ | ✅ — *was* ❌ `ReferenceError: list is not defined`, fixed upstream in #2769 |
| `map(range(0, n), fn)` | ✅ | ❌ `ReferenceError: map is not defined` |
| `push(a, 0)` | ✅ | ❌ `ReferenceError: push is not defined` |

The `list + [x]` row is the interesting one, because it failed *silently*.
`codegen/javascript.py` emitted `+` with no list special case, and in
JavaScript `array + array` is string concatenation. So on the JavaScript
backend:

```lateralus
let mut c = []
let mut j = 0
while j < 3 { c = c + [j]; j = j + 1 }
```

produced the **string** `"012"`, not the array `[0, 1, 2]`:

| | Python backend | JavaScript backend (before #2769) |
|---|---|---|
| `str(c)` | `[0, 1, 2]` | `012` |
| `c[0] == 0` | `True` | `false` |
| `c[1] + 1` | `2` | `11` |

with no diagnostic of any kind. Upstream PR
[#2769](https://github.com/bad-antics/lateralus-lang/pull/2769) routes `+`
through a runtime helper that dispatches on the type, and adds the missing
`list` / `slice` / `slice_list`; with it, this example runs identically on
both backends.

The example still carries the sequence as a **string** rather than a list.
That choice is now not strictly necessary, but it is kept because it is
backend-independent, keeps the output directly readable, and sidesteps the
`str()` formatting difference between the two backends (a list renders as
`[0, 1, 2]` on the Python backend and `0,1,2` on the JavaScript one).

Other differences found along the way:

* `range()` is **inclusive** of its upper bound on the JavaScript backend
  and **exclusive** on the Python backend (`range(0, 8)` has 9 elements
  there, 8 here). This one is still open.
* The JavaScript backend still has no `str_split`, no `push` and no
  `map`; the Python backend's preamble has all of those.
* The JavaScript backend *does* provide `pad_right`, `pad_left`, `upper`,
  `lower`, `split` (as `s.split(sep)`), `join`, `take`, `drop`, `sort`,
  `distinct` and more — a different set from the Python preamble's.

One more Lateralus semantic worth knowing, because it presents as a hang
rather than an error: **`/` is floating-point division** — `8 / 2` is `4.0`,
not `4`. A repeated-halving loop written as `e = e / 2` therefore never
reaches zero and runs forever. Integer division has to be written
`int(e / 2)`.

## Performance

Input: `B(2, 13)`, a sequence of 8 192 symbols. Three runs each, fastest
taken, with the empty-script baseline of the same language subtracted.

| Implementation | pure compute | vs Python |
|---|---:|---:|
| Python reference (`reference/debruijn.py`) | 5.33 ms | 1× |
| Lateralus → JavaScript backend | 13.96 ms | 2.62× slower |
| Lateralus → Python backend | 438.97 ms | 82.4× slower |

All three produce the same checksum (`303619891`).

The Python backend is much slower than the reference, but the transpiled
code is ordinary Python and the two implementations are line-for-line
equivalent — the gap is the Lateralus runtime's per-operation overhead.
The JavaScript backend is the same code with a much cheaper per-operation
cost, and it is the "after transpilation" baseline used here because
`lateralus c` only emits C99 source (it does not produce an executable)
and this machine has no C compiler (`gcc`/`clang`/`cl` are all absent).

The JavaScript backend was not benchmarked here while the example could
not run there at all; it runs now, and is benchmarked in the same way in
`bench.py`.

### Measuring this correctly took three attempts

The first measurement used `lateralus run` end to end and reported the
Lateralus side as 800 ms against Python's 4 ms — a 200× gap that was
entirely an artefact:

1. `.ltl` → Python transpilation: **~317 ms**
2. loading and executing the **30 KB runtime preamble** in the generated
   file: **~480 ms**
3. the algorithm: a few milliseconds

Both 1 and 2 are constant regardless of input size, and together they
swamp anything up to n ≈ 10⁵. `bench.py` uses the corrected methodology:
each implementation is compiled to a self-contained script, timed as a
whole, and then has the empty-script baseline of the same language
subtracted.

Note also that `lateralus c` only emits C99 source — it does not produce an
executable — and this machine has no C compiler (`gcc`/`clang`/`cl` are all
absent), so the JS backend is the "after transpilation" baseline used here.

## Backend portability

The implementation deliberately avoids three things:

* **`slice()`** — the JavaScript backend's runtime had no global `slice`
  (the Python backend's preamble does). Upstream PR #2769 adds `slice`,
  `slice_list` and `list` to the JavaScript runtime, so this is no longer
  a constraint; the example simply does not need them.
* **`list + [x]`** — on the JavaScript backend that was string
  concatenation rather than array concatenation. Fixed upstream in
  #2769, and this example now relies on it.
* **`import strings` / `import math`** — the stdlib import mechanism does
  not work on an unmodified checkout (upstream issue #260: `import <module>`
  is translated into a Python `import`, so `import strings` picks up
  Python's standard library instead of Lateralus's). The example therefore
  implements the two helpers it needs (`int_pow`, since Lateralus has no
  integer `pow`, and `pad_right`) locally.

One more Lateralus semantic worth knowing: **`/` is floating-point
division** — `8 / 2` is `4.0`, not `4`. A repeated-halving loop written as
`e = e / 2` therefore never reaches zero and runs forever. Integer
division has to be written `int(e / 2)`.

## How the algorithm works

```
db(t, p):
    if t > n:
        if n % p == 0: emit a[1..p]
    else:
        a[t] = a[t - p]
        db(t + 1, p)
        for j in range(a[t - p] + 1, k):
            a[t] = j
            db(t + 1, t)
```

`a` is a working array; `p` is the period of the Lyndon word currently
under construction. When the recursion reaches depth `n` and `n` is
divisible by `p`, the word `a[1..p]` is a Lyndon word of length dividing n,
and the concatenation of all such words in lexicographic order is the
smallest de Bruijn sequence.

Reference: <https://en.wikipedia.org/wiki/De_Bruijn_sequence>

## Disclosure

AI assistance was used to write the code, generate the test vectors, run the
cross-checks and draft this README. Every number quoted above comes from a
script in this directory that can be re-run, and every expected value in the
test suite is derived by the reference implementation rather than
transcribed.
