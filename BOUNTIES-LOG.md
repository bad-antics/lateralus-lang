# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original work, MIT-licensed, copyright the contributor.

## $25 — stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.grugbot.core` | `docs/blog/grugbot-weighted-selection.ltlml` + `examples/grugbot_weighted_select.ltl` | Zwk-tech | 2026-12-03 | Submitted (issue #1501) |

### Notes

- **issue #1501** — tutorial for `stdlib/grugbot.core`: `weighted_select` with
  a runnable example on the Python backend. Pins a seeded draw sequence for two
  unequal weights (1:3 gives `common rare common rare common` with seed 7),
  verifies the approximate proportional bias over 400 draws, and checks both
  documented fallbacks — first-action for all-zero weights and empty string
  for an empty list.
- The runnable example is self-contained (the `weighted_select` function from
  `stdlib/grugbot/core.ltl` is inlined in plain Lateralus) so it runs on the
  Python backend without stdlib-import inlining. Its five `@test` vectors pass.
- MIT licensed, original work.
