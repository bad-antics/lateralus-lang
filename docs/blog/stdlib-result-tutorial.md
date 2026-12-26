# Result Types in Lateralus

`stdlib/result.tl` models success and failure without exceptions: `ok(value)`
and `err(error)` build the two states; `.ok` discriminates; `.value` /
`.error` extract. The compiler preamble ships the `Ok` / `Err` constructors
with their canonical `repr`.

## The fixed vectors

```lateralus
let good = Ok(5)
let bad = Err("boom")

assert good.ok == true && bad.ok == false
assert good.value == 5
assert str(good) == "Ok(5)"
assert str(bad) == "Err('boom')"
```

Every state is pinned in `tests/stdlib_result_tutorial.ltl` — a compiler
change to the repr or the field layout cannot drift silently.

## Verify it

```text
python -m lateralus_lang check tests/stdlib_result_tutorial.ltl
python -m lateralus_lang run examples/result_tutorial.ltl
```
