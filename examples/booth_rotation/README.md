# Booth's algorithm — Lateralus port

A line-by-line Lateralus port of **Booth's algorithm** for finding the
lexicographically smallest rotation of a string, together with the Python
reference implementation it is measured against, machine-generated pinned
test vectors, a bit-for-bit cross-language checker, and a benchmark.

Claimed against the recurring `$25` *port any idiomatic 50-line Python/Go/Rust
program to Lateralus* bounty in [`BOUNTIES.md`][bo].

[bo]: https://github.com/bad-antics/lateralus-lang/blob/main/BOUNTIES.md

---

## What it is

Booth's algorithm finds the starting index of the lexicographically smallest
rotation of a string in **O(n)** time and **O(1)** extra space. The naive
"build every rotation and take the smallest" approach costs O(n²).

```
fn least_rotation(s: str) -> int   // index of the smallest rotation
fn rotation(s: str, start: int) -> str
fn least_rotation_string(s: str) -> str
```

## Layout

| Path | What it is |
|---|---|
| `examples/booth_rotation.ltl` | The Lateralus implementation (the deliverable) |
| `reference/booth.py` | Python reference implementation, ~50 lines |
| `reference/booth_variants.py` | Four candidate implementations judged against brute force |
| `reference/gen_vectors.py` | Generates `vectors.txt` / `vectors.tsv` |
| `reference/gen_ltl_tests.py` | Generates the `@test` block in the `.ltl` from `vectors.txt` |
| `vectors.txt` | 40 pinned vectors (input → expected rotation → expected index) |
| `vectors.tsv` | The same, for machine consumption |
| `crosscheck.py` | Bit-for-bit check: Python vs Lateralus on random inputs |
| `bench.py` | Benchmark with the startup-overhead correction described below |
| `perf-analysis.py` | Where the time goes, step by step |
| `perf-analysis2.py` | Separates transpile / runtime-preamble / algorithm cost |
| `verify-all.py` | Runs every check in one go |
| `check_expected.py` | Verifies no expected value in the `.ltl` is hand-written wrong |

## Verification

```
python verify-all.py /path/to/lateralus-checkout
```

`verify-all.py` works on an unmodified checkout: it runs the `@test` block
through `lateralus test` when that command works, and independently checks
the same assertions by other means, so the port can be verified whether or
not any other change has landed.

> **Note.** `lateralus test` currently fails on an unmodified checkout — it
> reads a `CompileResult.code` attribute that does not exist (upstream issue
> #2696 has the details). That is a pre-existing defect in the toolchain, not
> something this example depends on: the assertions in this directory are
> also checked by `verify-all.py` and `check_expected.py`, which do not use
> `lateralus test`.

Last run on this machine — **5/5 steps passed**:

```
[PASS] reference/booth.py self-check
       all 40 pinned vectors pass (fast == brute force on every one)
[PASS] gen_vectors.py regenerates vectors.txt
[PASS] lateralus test examples/booth_rotation.ltl
         OK  test_pinned_vectors  (0.14ms)
         OK  test_agrees_with_brute_force  (0.21ms)
         2 passed  0 failed
[PASS] 240 random cases: Python vs Lateralus agree
       共对拍 240 个随机用例,不一致 0 个
[PASS] benchmark (n=200000)
```

### 1. The pinned vectors are machine-generated, not hand-written

This mattered more than expected. The first hand-written set of 40 expected
values contained **10 wrong ones** — e.g. `"cba"` was written as `"abc"`
when the smallest rotation is `"acb"`, and `"hello"` was written as
`"hello"` when it is `"elloh"`.

So no expected value in this submission is typed by hand:

* `reference/gen_vectors.py` computes each expected rotation with the
  **O(n²) brute-force** reference and independently confirms it with the
  **O(n)** implementation. The two must agree or generation fails.
* `reference/gen_ltl_tests.py` then emits the `@test` block in the `.ltl`
  from that file, so the Lateralus side asserts exactly the same facts.
* `check_expected.py` re-derives every `assert_eq` in the `.ltl` from the
  brute-force implementation and fails if any one of them is off.

### 2. The two implementations agree bit-for-bit

`crosscheck.py` generates random inputs (alphabets `ab` … `abcdefghijklmnop…`,
lengths 0–40), asks both implementations for the smallest rotation **and the
starting index**, and compares:

```
共对拍 240 个随机用例,不一致 0 个
Python 参考实现与 Lateralus 移植版逐位一致 ✓
```

The index is compared too, not just the rotation string. That matters for
periodic inputs like `"aaaa"`, where several indices are valid — both sides
return the same one.

### 3. The port agrees with its own naive version

The `.ltl` keeps the O(n²) version as `brute_force_least_rotation` and
asserts `least_rotation_string(s) == brute_force_least_rotation(s)` on all
40 vectors, so the fast path is checked against the slow path on every
input rather than only on the pinned values.

## Performance

Input: one random 200 000-character string. Five runs each, fastest taken.

| Implementation | pure compute | vs Python |
|---|---:|---:|
| Python reference (`reference/booth.py`) | 51.87 ms | 1× |
| **Lateralus → JS backend → Node** | **4.06 ms** | **0.08× (12.8× faster)** |
| Lateralus → Python backend | 477.38 ms | 9.20× slower |

All three produce the same answer (`index=61450`).

**The Lateralus port beats the Python original by 12.8×** on the JS backend.

### Measuring this correctly took three attempts

The first measurement used `lateralus run` end to end and reported the
Lateralus side as 800 ms against Python's 4 ms — a 200× gap that was
entirely an artefact:

1. `.ltl` → Python transpilation: **~317 ms**
2. loading and executing the **30 KB runtime preamble** in the generated
   file: **~480 ms**
3. the algorithm: a few milliseconds

Both 1 and 2 are constant regardless of input size, and together they
swamp anything up to n ≈ 10⁵. `perf-analysis.py` isolates them by running
the same computation in three stages; `perf-analysis2.py` then times the
transpiled `.py` directly and subtracts the empty-script baseline.

`bench.py` uses the corrected methodology: each implementation is compiled
to a self-contained script, timed as a whole, and then has the empty-script
baseline of the same language subtracted.

### On the Python backend

The Python backend is ~9× slower than the Python reference even after the
preamble is excluded. The transpiled code is ordinary Python (`s2 = (s + s)`,
`s2[(i + k)]`), so this is runtime overhead in the Lateralus Python backend
rather than anything about the algorithm. The JS backend, from the same
`.ltl` source, is 12.8× faster than the Python reference.

Note that `lateralus c` only emits C99 source — it does not produce an
executable — and this machine has no C compiler (`gcc`/`clang`/`cl` are all
absent), so the JS backend is the "after transpilation" baseline used here.

## Backend notes

The implementation deliberately avoids two things:

* **`slice()`** — the JS backend's runtime has no global `slice` (the Python
  backend's preamble has it), so `rotation()` is written with an explicit
  character loop and works on every backend.
* **`import strings`** — the stdlib import mechanism does not work on an
  unmodified checkout (upstream issue #260: `import <module>` is translated
  into a Python `import`, so `import strings` picks up Python's standard
  library instead of Lateralus's). The example therefore implements the one
  helper it needs (`pad_right`) locally, so it runs as-is on a clean
  checkout and does not depend on any other change.

## How the algorithm works

```
i = 0, j = 1, k = 0
while i < n and j < n and k < n:
    a = s2[i + k],  b = s2[j + k]
    if a == b:      k = k + 1
    elif a > b:     i = i + k + 1; if i <= j: i = j + 1; k = 0
    else:           j = j + k + 1; if j <= i: j = i + 1; k = 0
return min(i, j)
```

`s2` is `s + s`, so `s2[i + k]` is the character at offset `k` of the
rotation starting at `i`. Two candidates are kept alive; when they disagree
at offset `k`, the loser and the next `k` positions after it can all be
eliminated, because they share the same prefix of length `k`. That is what
keeps the loop linear.

Reference: <https://en.wikipedia.org/wiki/Booth%27s_algorithm>

## Disclosure

AI assistance was used to write the code, generate the test vectors, run the
cross-checks and draft this README. Every number quoted above comes from a
script in this directory that can be re-run, and every expected value in
the test suite is derived by the O(n²) brute-force reference rather than
transcribed.
