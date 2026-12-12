# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original, MIT-licensed work by the listed contributor.

## $25 - stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.random` | `docs/blog/stdlib-random-tutorial.ltlml`, `examples/random_tutorial.ltl`, and `tests/stdlib_random_tutorial.ltl` | kylosonic | 2026-12-05 | Submitted via #1683 |

### Notes

- The tutorial covers deterministic seeding, half-open float ranges, inclusive
  integer ranges, shuffle-copy behavior, sampling without replacement, and the
  boundary between pseudo-random and cryptographic use cases.
- The runnable example uses only the reference runtime's random built-ins and
  writes a pinned seed-2026 sequence to standard output.
- The seven `@test` vectors cover seeded repeatability, a pinned mixed-operation
  sequence, bounded integers, half-open uniform floats, multiset-preserving
  shuffle, duplicate-free sampling, and member-only choice.
- AI assistance is disclosed in the issue and tutorial.
