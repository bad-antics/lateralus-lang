# stdlib/consistent_hash — ring-based node placement in Lateralus

`stdlib/consistent_hash.ltl` builds a classic consistent-hash ring with
configurable virtual-node density. Each `(node, replica)` pair is hashed
(FNV-1a/64 → 32-bit) onto a sorted point list; lookups binary-search the first
vnode clockwise from the key hash, with wraparound at the end of the ring.

## API

| fn | purpose |
|---|---|
| `new_ring(vnodes_per_node)` | empty ring `{vnodes, points, nodes}` |
| `add_node(r, name)` / `remove_node(r, name)` | maintain sorted points |
| `ring_size(r)` / `node_count(r)` | `len(points)` / `len(nodes)` |
| `hash_point(node, replica)` | vnode hash (FNV-1a/64 & 0xffffffff) |
| `lookup(r, key)` | owning node, `""` on empty ring |
| `lookup_n(r, key, n)` | top-n **distinct** nodes clockwise (replica set) |

## Walkthrough (pinned)

```text
r = new_ring(3); add alpha, beta, gamma
node_count = 3 · ring_size = 9              // 3 nodes × 3 vnodes

lookup(r, "user:1") = gamma                 // pinned (this ring's distribution)
lookup(r, "user:2") = gamma
lookup(r, "user:3") = gamma
lookup(empty_ring, "k") = ""

lookup_n(r, "user:1", 3) = [gamma, alpha, beta]   // distinct, clockwise order

remove_node(r, "beta") → node_count 2 · ring_size 6
lookup(r, "session:xyz") stays gamma        // beta owned nothing here → zero remap
```

## Files

- `examples/consistent_hash_tutorial.ltl` — runnable demo
- `tests/stdlib_consistent_hash_tutorial.ltl` — pinned vectors, 3 test fns

## Verify

```sh
python -m lateralus_lang check examples/consistent_hash_tutorial.ltl   # ✓ OK
python -m lateralus_lang run   examples/consistent_hash_tutorial.ltl   # prints pinned block
python -m lateralus_lang check tests/stdlib_consistent_hash_tutorial.ltl
```

Pinned tests executed: **3/3 PASS**.

## Notes (honest)

- **Latent stdlib bug documented:** `consistent_hash.ltl` calls
  `hash_fnv1a_64(...)`, but `stdlib/hash.ltl` exports `fnv1a_64` — there is no
  `hash_fnv1a_64` anywhere (also referenced by `merkle.ltl`). Running the
  stdlib module as-is raises `NameError`. The mirror defines the missing
  alias explicitly; an upstream rename would fix both modules.
- Binary search uses `idiv(lo + hi, 2)` in the mirror: plain `/` yields a
  float in this runner, which would break list indexing.
- With only 3 vnodes/node the distribution is lumpy — all three probe keys
  land on `gamma`. That's the pinned reality of this ring, not a claim of
  uniformity; raise `vnodes_per_node` for production spread.
