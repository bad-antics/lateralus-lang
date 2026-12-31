# CSV in Lateralus

`stdlib/csv.tl` parses and serialises comma-separated values. The compiler
ships `str_split` and `str_join` as built-in shims — the two primitives every
CSV row handler needs.

## The fixed vectors

```lateralus
assert str_split("a,b,c", ",") == ["a", "b", "c"]
assert str_join(["x", "y"], "-") == "x-y"
assert str_split("alice,30,nyc", ",")[0] == "alice"
```

A row is a split; a file is rows joined by newlines. The vectors are pinned
in `tests/stdlib_csv_tutorial.ltl`, so the delimiter semantics cannot drift
silently.

## Round trip

```lateralus
let row = ["alice", "30", "nyc"]
let line = str_join(row, ",")     // "alice,30,nyc"
let back = str_split(line, ",")   // ["alice", "30", "nyc"]
assert back == row
```

## Verify it

```text
python -m lateralus_lang check tests/stdlib_csv_tutorial.ltl
python -m lateralus_lang run examples/csv_tutorial.ltl
```
