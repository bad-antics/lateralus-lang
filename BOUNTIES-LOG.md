# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original work, MIT-licensed, copyright the contributor.

## $25 — stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.ranking` | `docs/blog/ranking-keyword-search.ltlml` + `examples/ranking_keyword_search.ltl` | Zwk-tech | 2026-11-30 | Submitted (issue #1311) |

### Notes

- **issue #1311** — tutorial for `stdlib.ranking`: how BM25 ranks three fixed
  documents against the keyword query `quick brown fox`. Walks through
  `tokenize`, `term_freq`, `build_index`, `rank_bm25`, and explains why a short
  full-match doc outranks a longer one that buries the same terms, while a
  document matching no query term scores exactly zero.
- The runnable example is self-contained (the BM25 slice of `stdlib/ranking.ltl`
  is inlined in plain Lateralus) so it runs on the Python backend without
  stdlib-import inlining. Its four `@test` vectors pass, pinning tokenization,
  term-frequency, the full ranking order `(1, 0, 2)`, and the zero score for the
  non-matching document.
- MIT licensed, original work.
