# BENCH

Benchmark notes for classic algorithms ported to Lateralus (see the
recurring micro-bounty in `BOUNTIES.md`). Entries record complexity and a
reproducible measurement method; wall-clock numbers belong to the machine
that ran them, so they are only added together with that machine's details.

## xor_basis (`stdlib/xor_basis.ltl`)

GF(2) linear basis over integers `0 <= x < 2^31`, stored as 31 slots
indexed by highest set bit.

| Operation | Time | Extra space |
| --- | --- | --- |
| `insert(basis, x)` | O(31) bit steps | O(1) |
| `max_xor(basis)` | O(31) bit steps | O(1) |
| `can_form(basis, x)` | O(31) bit steps | O(1) |
| `rank(basis)` | O(31) | O(1) |
| `build(values)` / `max_subset_xor(values)` | O(31 * n) | O(31) |

Deterministic work bound: building a basis from 100,000 values performs
at most 3,100,000 bit steps, and the basis never grows past 31 slots no
matter how many values are inserted. To time it, run
`max_subset_xor` over a fixed 100,000-element input in a loop, take the
median of at least 5 runs, and record CPU, OS, Lateralus version and the
input generator seed next to the result.

Pinned vectors: `tests/test_xor_basis.ltl`
(`max_subset_xor([3, 10, 5, 25, 2, 8]) == 31`).
