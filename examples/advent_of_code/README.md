# Advent of Code — Lateralus Solutions

Solutions are organized by year. Each file is self-contained: a small
input is embedded as a multi-line string so `lateralus test`
self-verifies against the expected answer for that input.

> **About the embedded inputs:** the `SAMPLE` in each 2024 file is a
> small, self-made input written for this repository — it is *not* an
> official Advent of Code example or puzzle input, and no Advent of
> Code problem text is reproduced. To solve your own puzzle input,
> replace the `SAMPLE` string in the day's file with your input; the
> `part1` / `part2` functions are input-agnostic. A few days expose a
> parameterised helper for the test (floor size, cheat threshold) with
> `part1` / `part2` defaulting to the puzzle's constants.

## Run

```sh
lateralus run examples/advent_of_code/2024/day01.ltl    # run with embedded input
lateralus test examples/advent_of_code/2024/day01.ltl   # verify answer
```

## Status

| Year | Days solved        | File          |
|------|--------------------|---------------|
| 2024 | 1–25 (all)         | [`2024/`](2024/) |
| 2023 | 1, 2, 3, 4, 5      | [`2023/`](2023/) |

Notes on individual days:

- Day 14 Part 2 returns the second of minimum robot-position variance
  within one period (the standard clustering signature of the hidden
  picture); verify visually against your input.
- Day 17 Part 2 builds the starting register one octal digit at a
  time, matching output suffixes; it assumes the usual loop-shaped
  program (output, shift, jump-if-nonzero).
- Day 24 Part 2 lists wires breaking ripple-carry-adder structure,
  which are the swapped outputs in a swapped-adder circuit.
- Day 25 has a single part.
