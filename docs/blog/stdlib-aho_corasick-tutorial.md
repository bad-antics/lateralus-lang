# Multi-Pattern Matching in Lateralus: stdlib/aho_corasick.ltl

## 1. Introduction

Searching for many patterns at once — virus signatures, keyword
highlighting, log token extraction — naively costs `O(|text| ×
|patterns|)`. The **Aho-Corasick automaton** builds a goto/fail/output
machine once, then finds *every* occurrence of *every* pattern in a
single `O(|text| + |matches|)` scan. `stdlib/aho_corasick.ltl`
implements it with parallel-list node tables.

## 2. How It Works

`build(patterns)` returns a dict:

```
auto = {
  "goto":    [ {byte -> child_id}, ... ],   // trie edges
  "fail":    [ fallback_node_id, ... ],     // KMP-style suffix links
  "output":  [ [pattern_ids], ... ],        // matches ending at node
  "patterns":[ original pattern list ],
}
```

During `build`, a BFS computes each node's **failure link** (longest
proper suffix that is also a trie prefix) and merges the fallback's
output list into the node's own — so a single state visit reports all
patterns ending there, including suffix-nested ones like `"he"` inside
`"she"`.

## 3. The `stdlib/aho_corasick.ltl` API

| Function | Signature | Returns | Notes |
|---|---|---|---|
| `build` | `(patterns) -> dict` | automaton | build once, scan many |
| `find_all` | `(auto, text) -> list` | `[[pid, end], ...]` | end **exclusive** |
| `find_all_starts` | `(auto, text) -> list` | `[[pid, start], ...]` | derived |
| `contains_any` | `(auto, text) -> bool` | any match? | early exit |

## 4. Pinned Vectors — the Classic `ushers` Example

Patterns `["he","she","his","hers"]` on text `"ushers"`:

- At index 3 (`e`), the automaton sits at node `"she"` — its output
  lists **its own** pattern id `1` first, then the fail-merged suffix
  pattern `0` (`"he"`). So hits are `[[1,4],[0,4]]`, own-before-fallback.
- At index 5 (`s`), node `"hers"` completes → `[3,6]`.
- `find_all` → `[[1,4],[0,4],[3,6]]`;
  `find_all_starts` → `[[1,1],[0,2],[3,2]]`.

Other pinned edges:

- **Nested patterns**: `["a","aa"]` on `"aa"` → `[[0,1],[1,2],[0,2]]`
  — the second `a` reports `"aa"` then fail-merges `"a"`.
- **Overlapping repeats**: `"ana"` in `"banana"` → ends at exclusive
  positions `4` and `6`.
- Positions are **end-exclusive** (`i+1` at emission); `start =
  end - len(pattern)`.
- `find_all(auto, "")` → `[]`; `contains_any(auto, "")` → `false`.
- Node outputs order own patterns **before** fail-merged ones — the
  merge appends fallback outputs after the node's own.

## 5. Runnable Example

`examples/aho_corasick_tutorial.ltl` builds the CLRS automaton, scans
`"ushers"`, converts hits to start positions, and reuses the automaton
across texts — run it with
`lateralus run examples/aho_corasick_tutorial.ltl`.

## 6. Exercises

1. Implement `find_all_with_text(auto, text)` returning
   `[pattern, start, end]` triples.
2. Build a keyword highlighter: mark all `find_all_starts` ranges.
3. Use `contains_any` as a cheap pre-filter before a regex pass.
4. Measure: time `find_all` vs per-pattern `index_of` on 1k patterns.
