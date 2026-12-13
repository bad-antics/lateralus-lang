# LRU Caches in Lateralus: stdlib/lru.ltl

## 1. Introduction

An LRU (Least Recently Used) cache evicts the stalest entry when full —
the standard bounded memoisation structure for memoised functions,
API response caching, and paging. `stdlib/lru.ltl` implements one as a
map with an explicit recency list.

## 2. Representation

```
cache = {
  "data":     { key -> value },
  "order":    [key, ...],        // index 0 = LRU, last = MRU
  "capacity": int,
  "hits":     int,
  "misses":   int,
}
```

`get` and `put` **mutate the map in place** *and* return it (get
returns `[cache, value]`), so always thread the returned cache through
your calls.

## 3. The `stdlib/lru.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `(capacity) -> map` | cache | counters zeroed |
| `from_pairs` | `(pairs, capacity) -> map` | cache | sequential puts |
| `put` | `(c, key, value) -> map` | cache | evicts LRU at cap |
| `get` | `(c, key) -> list` | `[cache, value]` | promotes on hit |
| `remove` | `(c, key) -> map` | cache | missing key = no-op |
| `has` | `(c, key) -> bool` | membership | **no** promote/count |
| `size` / `capacity` | `(c)` | int | `len(order)` / field |
| `is_empty` / `is_full` | `(c) -> bool` | state | |
| `hits` / `misses` | `(c) -> int` | counters | |
| `hit_rate` | `(c) -> float` | `[0,1]` | `0.0` when no lookups |
| `all_keys` | `(c) -> list` | keys | LRU → MRU order |
| `stats` | `(c) -> map` | summary | size/cap/hits/misses/rate |
| `clear` | `(c) -> map` | emptied | resets counters too |
| `resize` | `(c, new_cap) -> map` | cache | evicts LRU when shrinking |

## 4. Pinned Edge-Case Vectors

- **Eviction order**: `new(2)` + put a,b,c → `all_keys` = `["b","c"]` —
  `"a"` (LRU) is evicted; order list is always LRU→MRU.
- **Update promotes**: `put` on an existing key updates the value
  *and* moves it to MRU — it does not count as a hit.
- **`get` contract**: returns `[cache, value]`; a miss returns
  `[cache, nil]` and increments `misses`. A hit increments `hits` and
  reorders.
- **`has` is side-effect free**: no promotion, no counter changes.
- **Capacity-0 quirk**: `put` only evicts when `capacity > 0`, so a
  `new(0)` cache still accepts entries — `size` grows while
  `is_full` reports true (`len(order) >= 0`).
- **`hit_rate`** = `hits / (hits + misses)`; `0.0` before any lookup.
- **`resize` shrink** evicts from the LRU end until `len(order) <=
  new_capacity`; `resize` grow keeps everything.
- **`clear` resets counters**, not just entries.
- **`from_pairs`** applies pairs in order — for `capacity=1`,
  `[["a",1],["b",2]]` keeps only `"b"`.

## 5. Runnable Example

`examples/lru_tutorial.ltl` builds a capacity-2 cache, triggers an
eviction, exercises hit/miss accounting and `hit_rate`, then demos
`resize` and `clear` — run it with
`lateralus run examples/lru_tutorial.ltl`.

## 6. Exercises

1. Implement `memoize(f, capacity)` wrapping an LRU around `f`.
2. Write `lru_peek(c, key)` — lookup without promotion (use `has` +
   `c["data"][key]`).
3. Build a TTL cache on top: store `[value, timestamp]` pairs.
4. Use `stats` to log hit-rate periodically in a server loop.
