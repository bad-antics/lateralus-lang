# Lateralus Bounties

> First-come, first-merged. One bounty per person per quarter. Payment via
> GitHub Sponsors, Ko-Fi, or BTC/LN — contributor's choice.

Bounties are paid from the project's sponsor revenue. They exist to get
real work done on the fringes where the core maintainers don't have
bandwidth, not to replace good contributions made for love.

If you want to claim a bounty, open an issue titled `[bounty] <name>` on
the repo before you start so we can mark it taken.

---

## 🟢 Currently open

### `[bounty] benchmark-ingest` — $250
Extend `benchmarks/run_benchmarks.py` to drop `import xxhash` / `import
lz4` / `import chacha20` / `import aho_corasick` modules into a combined
source file and run five new micro-benchmarks:

1. xxhash64 over 2 MB of data
2. lz4 compress + decompress round-trip of 4 MB
3. chacha20 encrypt 1 MB
4. aho_corasick search of 1,000 patterns in 1 MB of text
5. radix_sort_u32 on 100,000 keys

Matching Python + Node reference implementations, same inputs, same
expected outputs. Results committed as `benchmarks/results/stdlib_results.md`.

**Why:** gives the speed story its second chapter. The existing
fib/sieve/mandelbrot numbers show raw compute speed; these show
real-workload codec and crypto speed.

### `[bounty] playground-gallery` — $200
Wire up `docs/website/playground/` to load pre-made examples from a
dropdown. Seed with one entry per Spiral Wave (currently waves 5–10)
plus the existing basics. Each entry is the full `examples/spiral_*.ltl`
source ready to run.

**Why:** every visitor gets an in-browser "wow" without reading the repo.

### `[bounty] lsp-hover-signatures` — $300
Lateralus already ships an LSP (`lateralus lsp`). Extend the hover
provider so that hovering a stdlib function name shows its signature
plus the first docstring line. The signatures can be parsed from
`stdlib/*.ltl` at startup; no extra data files needed.

**Why:** makes the language feel "real" in VSCode — autocomplete +
inline docs is the baseline expectation for any stdlib-heavy language.

### `[bounty] rosetta-20` — $150
Add Lateralus solutions to 20 tasks on [rosettacode.org](https://rosettacode.org)
covering the lanes we're strongest in (hashes, codecs, formats, search).
Tasks go under `examples/rosetta/` in the repo with a README mapping
each to its Rosetta URL.

**Why:** free discoverability. Rosetta Code is indexed by every
programming-language aggregator on the internet.

### `[bounty] aoc-2024-all-25` — $500
Solve all 25 Advent of Code 2024 problems in idiomatic Lateralus,
under `examples/advent_of_code/2024/`, one file per day, with test
inputs and expected outputs as `@test` blocks. No solutions that
rely on external data files — inputs pasted as multi-line strings
so `lateralus test` self-verifies.

**Why:** AoC solutions are one of the most-searched "languages in
X" artefacts on GitHub. 25 of them in one commit is a calling card.

### `[bounty] stdlib.fmt tutorial for fixed-width output` — $25
This tutorial demonstrates how to use `stdlib.fmt` to create fixed-width output for an inventory line using `pad_left` and `pad_right`. The tutorial includes a runnable example and an exact expected-output test vector.

#### Example Code