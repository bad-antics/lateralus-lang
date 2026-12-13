# Bounties Log

Claims against the recurring micro-bounties in `BOUNTIES.md`. Entries are
original work, MIT-licensed, copyright the contributor.

## $25 — stdlib module tutorial

| Module | Deliverable | Claimed by | Date | Status |
|---|---|---|---|---|
| `stdlib.science` | `docs/blog/science-temperature-conversions.ltlml` + `examples/science_temperature.ltl` | Zwk-tech | 2026-12-03 | Submitted (issue #1496) |

### Notes

- **issue #1496** — tutorial for `stdlib.science`: temperature conversions.
  Walks through `celsius_to_fahrenheit`, `fahrenheit_to_celsius`,
  `celsius_to_kelvin`, and `kelvin_to_celsius`, pinning the freezing point
  (`0 C = 32 F`), the boiling point (`100 C = 212 F`), the shared `-40` point,
  the Kelvin offset, and a lossless Kelvin round trip.
- The runnable example is self-contained (the four conversion functions from
  `stdlib/science.ltl` are inlined in plain Lateralus) so it runs on the
  Python backend without stdlib-import inlining. Its five `@test` vectors
  pass, pinning every conversion at a known-answer point.
- MIT licensed, original work.
