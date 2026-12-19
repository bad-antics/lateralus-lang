# Result & Option in Lateralus: stdlib/result.ltl

## 1. Introduction

`stdlib/result.ltl` brings Rust-style error handling to Lateralus:
a `Result` type (`Ok`/`Err`), an `Option` type (`Some`/`None`),
combinators for chaining, `try_call` wrappers that convert thrown
exceptions into `Err` values, and helpers for lists of results.

## 2. Value Shapes

Both types are tagged maps:

```
Ok    = {"_tag":"Ok",  "value":v, "is_ok":true,  "is_err":false}
Err   = {"_tag":"Err", "error":e, "is_ok":false, "is_err":true}
Some  = {"_tag":"Some","value":v, "is_some":true, "is_none":false}
None  = {"_tag":"None","is_some":false,"is_none":true}
```

Note: map literals in Lateralus only accept **identifier keys** —
build string-keyed maps via `{}` + `m["key"] = v` if you need custom
shapes. The stdlib internally uses `"_tag"`/`"value"`/`"error"`.

## 3. The `stdlib/result.ltl` API

| Group | Functions |
|---|---|
| Result | `ok`, `err`, `is_ok`, `is_err`, `is_result`, `unwrap`, `unwrap_or`, `unwrap_err` |
| Combinators | `map_result`, `map_err`, `and_then`, `or_else`, `flatten` |
| Option | `some`, `none`, `is_some`, `is_none`, `unwrap_option`, `unwrap_option_or`, `map_option`, `option_and_then`, `option_or`, `option_to_result`, `result_to_option` |
| Exceptions | `try_call`, `try_call_with` |
| Collections | `collect_results`, `partition_results` |

## 4. Pinned Edge-Case Vectors

- **`unwrap`** returns `value` on `Ok` and throws on `Err`;
  `unwrap_or`/`unwrap_err` are the safe variants.
- **`map_result`** only maps `Ok` values — `Err` passes through
  unchanged (same for `map_err` on errors only).
- **`and_then`** chains Results (flattening one level);
  **`or_else`** recovers from `Err` by returning a new Result.
- **`flatten`** unwraps `Ok(Ok(x))` → `Ok(x)` and `Ok(Err(e))` →
  `Err(e)`; a top-level `Err` passes through.
- **`is_result`** guards by `_tag` — rejects non-maps, wrong tags,
  and non-string values.
- **`option_to_result`** converts `Some→Ok`, `None→Err(error)`;
  **`result_to_option`** converts `Ok→Some`, `Err→None`.
- **`try_call`/`try_call_with`** wrap `f()`/`f(arg)` in try/catch —
  thrown values become `Err(error)` verbatim.
- **`collect_results`** returns `Err` on the **first** error
  encountered (short-circuits); `partition_results` splits into
  `{oks, errs}` preserving order.

## 5. Runnable Example

`examples/result_tutorial.ltl` pipes a value through
`ok → map_result → unwrap`, recovers an `Err` via `or_else`,
round-trips Result↔Option, captures a thrown parse error with
`try_call_with`, and partitions a mixed batch — run with
`lateralus run examples/result_tutorial.ltl`.

## 6. Exercises

1. Write `unwrap_or_else(r, f)` that calls `f` only on `Err`.
2. Implement `result_all(list)` returning `Ok(list)` or first `Err`.
3. Add `zip_results(a, b)` combining two Results pairwise.
4. Build `retry(f, n)` using `try_call` in a loop.
