# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original work, MIT-licensed, copyright the contributor.

## $25 — stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.signals` | `docs/blog/signals-moving-average-transients.ltlml` + `examples/signals_moving_average.ltl` | Zwk-tech | 2026-11-27 | Submitted (issue #1075) |
| `stdlib.parquet` | `docs/blog/parquet-footer-tutorial.ltlml` + `examples/parquet_footer_pointer.ltl` | Zwk-tech | 2026-11-30 | Submitted (issue #1280) |

### Notes

- **issue #1075** — tutorial for `stdlib.signals.moving_average`: why a transient
  at the start of a clip reads as a decaying `6, 3, 2` ramp while one in the
  middle reads as a flat `2, 2, 2` plateau, explained via the `min(i + 1, w)`
  denominator. Runnable example pinned to `[0.0, 0.0, 2.0, 2.0, 2.0, 0.0]`
  and `[6.0, 3.0, 2.0, 0.0]`.
- The runnable example is self-contained (moving_average reimplemented in plain
  Lateralus) so it runs on the Python backend without stdlib-import inlining.
  Its three `@test` vectors pass.
- MIT licensed, original work.

- **issue #1280** — tutorial for `stdlib.parquet.parse_footer_pointer`: locating a
  Parquet footer from its trailing 8 bytes, the three validation checks (min size,
  trailing `PAR1` magic, length sanity), and the malformed-trailer rejection.
  Runnable example pinned to a 1113-byte body + 730-byte footer fixture
  (`footer_offset=1113`, `footer_len=730`, total 1851) plus a round-trip, a
  malformed-trailer and a too-short case.
- The example is self-contained (framing helpers inlined in plain Lateralus) so it
  runs on the Python backend without stdlib-import inlining. Its four `@test`
  vectors pass.
- MIT licensed, original work.
