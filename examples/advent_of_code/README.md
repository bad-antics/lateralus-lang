# Advent of Code — Lateralus Solutions

Solutions are organized by year. Each file is self-contained: the
official sample (or the problem's documented walk-through) is embedded
as a multi-line string so `lateralus test` self-verifies.

## Why this exists

1. Onboarding bait: "AoC solutions in X language" is how half the
   world first encounters a new language.
2. Regression suite for stdlib: real puzzles exercise real code
   paths — parsing, hashing, search, number theory.
3. Showcases the niche: some of these problems are *trivial* if your
   stdlib already ships Aho-Corasick or Roaring bitmaps.

## Run

```sh
lateralus run examples/advent_of_code/2024/day01.ltl    # run with embedded input
lateralus test examples/advent_of_code/2024/day01.ltl   # verify answer
```

To check the whole 2024 set:

```sh
for f in examples/advent_of_code/2024/day*.ltl; do
  echo "=== $f ==="
  lateralus test "$f" || exit 1
done
```

## Status

| Year | Days solved | File |
|------|-------------|------|
| 2024 | **1–25 (complete)** | [`2024/`](2024/) |
| 2023 | 1, 2, 3, 4, 5 | [`2023/`](2023/) |

### 2024 notes

Every day is written in idiomatic Lateralus (`fn`, `@test`, `assert_eq`)
and is checked against the official sample from [adventofcode.com](https://adventofcode.com/2024).
Days 1–3 were already in the tree; days 4–25 are new in this work.

A few puzzles do not publish a part-2 sample on the public first page
(or have no part 2). Those files still implement part 2 and document
what the tests cover:

| Day | Part 2 testing |
|-----|----------------|
| 11 | Official 6-blink and 25-blink counts; 75 blinks is asserted to grow |
| 14 | Official part-1 safety factor and the documented wrap-around walk-through. The Christmas-tree search is implemented for a real 101×103 input; there is no official sample tree. |
| 20 | Official 2-picosecond cheat histogram (44 / 5 / 1). The puzzle's "save ≥ 100" threshold is 0 on the sample track. |
| 21 | Official part-1 complexity 126384 and 029A length 68. Depth 25 is implemented and asserted to be longer than depth 2. |
| 24 | Official part-1 samples (4 and 2024). Part 2 (four swapped adder outputs) is tested on a tiny synthetic 2-bit adder with a known swap, because the public samples are not adders. |
| 25 | Official lock/key fit count (3). There is no part 2. |

Days 17 and 22 also include the official extra examples that appear
after part 1 is unlocked (the quine program whose lowest A is 117440,
and the banana-sequence sample whose best sale is 23).
