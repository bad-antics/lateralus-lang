# Prefix Tries in Lateralus: stdlib/trie.ltl

## 1. Introduction

A trie (prefix tree) stores strings as root-to-node paths, sharing
common prefixes — the structure behind autocomplete, spell-check
dictionaries, and IP routing tables. `stdlib/trie.ltl` implements one
with maps: each node is `{"children": {char→node}, "is_end": bool,
"value": any}`.

## 2. Node Structure

```
node = {
  "children": { "a": node, "b": node, ... },  // keyed by single char
  "is_end":   bool,                          // terminal = a real key
  "value":    any,                           // payload at terminal
}
```

`insert` walks/creates one child per character, then marks `is_end`
and stores `value` at the final node. `get` follows the path and
returns `value` only if the terminal node has `is_end` set.

## 3. The `stdlib/trie.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `new` | `() -> map` | root node | `is_end=false`, `value=nil` |
| `from_pairs` | `(pairs) -> map` | trie | `[key, value]` pairs |
| `from_words` | `(words) -> map` | trie | values = `true` |
| `insert` | `(t, key, value) -> map` | trie | mutates + returns root |
| `get` | `(t, key)` | value / `nil` | terminal only |
| `has` | `(t, key) -> bool` | membership | `is_end` check |
| `has_prefix` | `(t, prefix) -> bool` | path exists | **not** a key check |
| `keys_with_prefix` | `(t, prefix) -> list` | keys | sorted output |
| `count_prefix` | `(t, prefix) -> int` | count | |
| `longest_prefix` | `(t, word) -> str` | longest key prefix | `""` if none |
| `all_keys` | `(t) -> list` | all keys | sorted |
| `size` | `(t) -> int` | key count | terminal nodes only |
| `is_empty` | `(t) -> bool` | | |

## 4. Pinned Edge-Case Vectors

- **Path ≠ key**: `has_prefix("ca")` is true when `"cat"`/`"car"`
  exist, but `has("ca")` is false — the node exists yet `is_end` is
  unset. `get` returns `nil` for non-terminal paths.
- **Sorted enumeration**: `_collect_keys` iterates children in
  `sorted(char)` order, so `all_keys`/`keys_with_prefix` return
  **lexicographically sorted** lists. For `["cat","car","dog","cart"]`,
  `keys_with_prefix("ca")` → `["car","cart","cat"]` (DFS pre-order:
  `car` before its child `cart`, then `cat`).
- **`longest_prefix` semantics**: returns the longest *stored key*
  that prefixes `word` — `longest_prefix("cater")` → `"cat"`;
  `longest_prefix("do")` → `""` because the `d→o` path exists but no
  key ends there.
- **Empty key**: `insert(t, "", v)` marks the root terminal —
  `get(t, "")` returns `v`.
- **Overwrite**: re-`insert`ing a key replaces `value` without
  duplicating — `size` counts terminal nodes, so it stays 1.
- **`from_words`** stores `true` as each value.

## 5. Runnable Example

`examples/trie_tutorial.ltl` builds a word trie, contrasts `has` vs
`has_prefix`, lists prefix matches, and resolves longest-prefix lookups
— run it with `lateralus run examples/trie_tutorial.ltl`.

## 6. Exercises

1. Implement `fuzzy_prefix(t, prefix, max_dist)` — prefix match plus
   one-edit tolerance at the boundary.
2. Write `autocomplete(t, prefix, n)` returning the first `n` keys.
3. Build a spell-checker: `nearest(t, word)` via `longest_prefix` +
   sibling exploration.
4. Store `[key, posting_list]` pairs for an inverted index.
