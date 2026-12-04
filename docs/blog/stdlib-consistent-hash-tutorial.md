# Consistent Hashing in Lateralus: stdlib/consistent_hash.ltl

## 1. Introduction

`stdlib/consistent_hash.ltl` implements a classic consistent-hash
ring: each physical node owns `vnodes_per_node` virtual points hashed
onto a 32-bit ring via FNV-1a/64. Lookups binary-search for the first
virtual point clockwise of the key's hash and wrap around the end.

## 2. The `stdlib/consistent_hash.ltl` API

| Function | Purpose |
|---|---|
| `new_ring(vnodes)` | Empty ring map `{vnodes, points, nodes}` |
| `ring_size` / `node_count` | Virtual points / registered nodes |
| `hash_point(node, replica)` | `fnv1a_64(node + "#" + replica) & 0xffffffff` |
| `insort(points, entry)` | Sorted-insert helper (ring stays ordered) |
| `add_node(r, name)` | Fan out vnodes; **skips duplicates** |
| `remove_node(r, name)` | Drop all points + name for that node |
| `lookup(r, key)` | Owning node name; `""` on empty ring |
| `lookup_n(r, key, n)` | Up to `n` distinct nodes clockwise |

## 3. Pinned Edge-Case Vectors

- **Empty ring**: `lookup` returns `""`, `lookup_n` returns `[]`.
- **Duplicate `add_node`** is a no-op — `ring_size`/`node_count`
  unchanged.
- **Ring points** = `vnodes_per_node * node_count`, kept sorted by
  hash via insertion sort.
- **`hash_point`** hashes the literal string `"node#replica"` —
  replica indices `0..vnodes-1`.
- **Wrap-around**: a key hashing above every point maps to the
  lowest-hash point (index 0).
- **`lookup_n`** walks clockwise collecting *distinct* node names,
  skipping repeat vnodes of the same node; the first element is the
  same node `lookup` would return.
- **`remove_node`** deletes only that node's points — other keys keep
  their owners; keys formerly owned by the removed node migrate to
  the next clockwise point.

Verified owner assignments (vnodes=3, nodes `a`,`b`,`c`, keys hashed
with an independent Python FNV-1a/64 implementation):
`"aaa"` → `c`, `"axaa"` → `b` (and `lookup_n(...,2)` → `["b","a"]`),
`"baa"` → `a`.

## 4. Runnable Example

`examples/consistent_hash_tutorial.ltl` builds a 3-node ring,
prints key→node assignments, lists replica owners, and shows key
migration after `remove_node` — run with
`lateralus run examples/consistent_hash_tutorial.ltl`.

## 5. Exercises

1. Add `rebalance(r, new_vnodes)` to change density live.
2. Implement `lookup_with_fallback(r, key, excludes)` skipping
   failed nodes.
3. Write `ownership_stats(r)` → per-node key counts for a key list.
4. Add weighted nodes via `vnodes_per_node` proportional to capacity.
