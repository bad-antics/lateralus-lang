# Promises in Lateralus

`stdlib/promise.ltl` defines the promise contract: `make` for resolution,
`make_error` for rejection, `then` to chain transformations onto successful
values, and `catch` to recover from failures. This tutorial pins the four
laws of that contract.

## Resolution and rejection

A promise is born in one of two states. `make(value)` resolves immediately;
`make_error(error)` rejects:

```lateralus
let ok = promise_make(5)               // state = resolved, value = 5
let bad = promise_make_error("boom")   // state = rejected, error = "boom"
```

## `then` chains only on success

`then` applies its function when the promise is resolved, and passes
rejections through untouched — the reason rejections propagate down a chain:

```lateralus
let p = promise_then(promise_make(5), double)
assert p["state"] == "resolved" && p["value"] == 10

let r = promise_then(promise_make_error("boom"), double)
assert r["state"] == "rejected" && r["error"] == "boom"   // unchanged
```

## `catch` recovers

`catch` is the mirror image: it passes resolutions through and maps a
rejection to a fresh resolved value, re-entering the chain:

```lateralus
let c = promise_catch(promise_make_error("boom"), recover)
assert c["state"] == "resolved" && c["value"] == 0
```

## Pinned vectors

`tests/stdlib_promise_tutorial.ltl` pins all four laws — `then` chains,
`then` skips rejections, `catch` recovers, `catch` passes resolutions
through — so the state machine cannot drift silently.

## A note on running the example

The module source is currently JS-flavored pseudocode awaiting the parser
(issue #114), and `import promise` does not resolve in the runner
(issue #260). Following the established pattern in
`examples/spiral_ranking.ltl`, `examples/promise_tutorial.ltl` inlines a
faithful mirror of the contract with an attribution header.

```text
python -m lateralus_lang check tests/stdlib_promise_tutorial.ltl
python -m lateralus_lang run examples/promise_tutorial.ltl
```
