# BLAKE2s in Lateralus

`stdlib/blake2s.tl` is the fast256-bit hash: the compiler ships `blake2s` as
a built-in shim, so hashing needs no import.

## The fixed vector

The classic test input `"abc"`:

```lateralus
assert blake2s("abc") == "aa4938119b1dc7b87cbad0ffd200d0ae"
assert len(blake2s("")) == 32 * 2   // hex digest,32 bytes
```

The digest is pinned in `tests/stdlib_blake2s_tutorial.ltl` — a change to the
compression function cannot slip through silently.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_blake2s_tutorial.ltl
python -m lateralus_lang run examples/blake2s_tutorial.ltl
```
