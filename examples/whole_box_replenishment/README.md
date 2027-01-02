# Whole-box replenishment optimizer (#3082)

Python reference and Lateralus port for the recurring Python-port bounty in
[bad-antics/lateralus-lang#3082](https://github.com/bad-antics/lateralus-lang/issues/3082).

## Problem

Given a demand in whole units and box offers `(units, price_cents)`, choose a
multiset of boxes (boxes may be bought more than once) whose total units cover
the demand, optimising lexicographically:

1. total cost in cents — minimise
2. surplus units (`total_units - demand`) — minimise
3. number of boxes — minimise

Spec example: demand `17`, offers `(5, 3200), (10, 6000), (12, 6900)` →
one 5-pack + one 12-pack → `cost=10100`, `surplus=0`, `boxes=2`.

## Files

- `whole_box_replenishment.py` — Python reference: `optimize(demand, offers)`
  returns `(cost_cents, surplus_units, box_count, boxes)`; every optimal plan has
  total units `< demand + max_offer_units`, so an exact DP over total units is
  provably optimal. Also contains `exhaustive(demand, offers)`, an independent
  brute-force enumerator used only for cross-checking.
- `test_whole_box_replenishment.py` — 404 checks: the 4 fixed cases plus 400
  deterministic pseudo-random cases cross-checked against `exhaustive`.
- `whole_box_replenishment.ltl` — Lateralus port with 4 `@test` functions.

## Verification

```
$ python3 examples/whole_box_replenishment/whole_box_replenishment.py
demand=17 offers=[(5, 3200), (10, 6000), (12, 6900)]
cost=10100 surplus=0 boxes=2 plan=[(5, 3200), (12, 6900)]

$ python3 examples/whole_box_replenishment/test_whole_box_replenishment.py
OK: 404 checks passed (4 fixed + 400 exhaustive cross-checks)

$ lateralus check examples/whole_box_replenishment/whole_box_replenishment.ltl
✓ examples/whole_box_replenishment/whole_box_replenishment.ltl: OK

$ lateralus run examples/whole_box_replenishment/whole_box_replenishment.ltl
demand=17 offers=[5:3200, 10:6000, 12:6900]
cost=10100 surplus=0 boxes=2 counts=[1, 0, 1]
tie-break demand=10: cost=200 surplus=0 boxes=2 counts=[2, 0]
```

The four `@test` functions were also called explicitly from a temporary
`main()` and executed with `lateralus run` — all assertions passed.

### Pre-existing toolchain limits observed (not caused by this example)

- `lateralus test <file>` crashes for every file tried
  (`AttributeError: 'CompileResult' object has no attribute 'code'`), including
  `examples/testing_demo.ltl`. This is why the `@test` functions were verified
  by calling them from `main()` instead.
- `lateralus c` emits `list` verbatim as a C type for `list`-annotated
  parameters/returns (`unknown type name 'list'`), and `lateralus build` fails
  with `CodegenError: Unresolved label: 'len'`. A C-backend wall-time number
  is therefore not available for this list-based example; the Lateralus
  interpreter (`lateralus run`) is used instead.

## Wall-time comparison (identical inputs)

200 deterministic pseudo-random cases (demand 1–120, 2–4 offers), accumulated
checksum `486981513302` — Python and Lateralus produced the **same** checksum:

| Path | Time (200 cases) |
|---|---|
| Python `optimize` (CPython 3.x) | ~0.004 s |
| `lateralus run` (interpreter, includes ~0.27 s startup) | ~0.35 s |

Once the C backend learns `list` parameters and `len`, the intended comparison
is `lateralus c` → `gcc -O2` vs CPython on the same workload.
