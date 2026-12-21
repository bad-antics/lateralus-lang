# Tries in Lateralus

`stdlib/trie.ltl` stores string keys character-by-character: `insert` walks
each char through a `children` map, `has`/`get` answer exact lookups, and
`has_prefix`/`count_prefix` answer prefix questions in O(key length).

## The fixed vectors

```lateralus
let t = from_words(["cat", "car", "dog"])
assert has(t, "cat")            // true
assert not has(t, "ca")         // partial ≠ key
assert has(t, "dog")
assert has_prefix(t, "ca")      // true — prefix exists
assert count_prefix(t, "ca") ==2
assert get(t, "cat") == true    // value from from_words
```

Nodes are plain maps (`children`/`is_end`/`value`) — inspectable with
`keys()`, serialisable as data. All six vectors pinned in
`tests/stdlib_trie_tutorial.ltl` (inline-mirror per #260; `substr` →
`slice(i, i+1)` in the runner).

## Verify it

```text
python -m lateralus_lang check tests/stdlib_trie_tutorial.ltl
python -m lateralus_lang run examples/trie_tutorial.ltl
```
