# WASM playground runtime

Runs Lateralus programs in the browser through the WASM backend's host
ABI. User code is never sent to a server: there is no `/api/run` call
and no simulated-output fallback. Unsupported programs say so.

## Files

- `wasm-runtime.js` — host-import shim + WAT-subset assembler +
  Lateralus-subset compiler. Browser (`window.LateralusWasm`) and
  Node (`module.exports`) compatible.
- `playground-wiring.js` — connects `#editor` / `#output` / `#runBtn`
  to the runtime (`LateralusWasmPlayground.run(code, outputEl)`).
- `playground-wasm.html` — standalone demo page using the two scripts.
- `../../tests/wasm_playground.test.mjs` — Node tests
  (`node --test tests/wasm_playground.test.mjs`).

## Host ABI (`env.*`)

| Import | Meaning |
|---|---|
| `ltl_println_i64(i64)` | print an integer (emitted by the current backend) |
| `ltl_println_f64(f64)` | print a float (emitted by the current backend) |
| `println(ptr, len)` / `print(ptr, len)` / `ltl_println_str(ptr, len)` | print a UTF-8 string from linear memory |
| `http_get(urlPtr, urlLen, outPtr, outCap) -> i32` | copy a prefetched response body into memory; `-1` if not prefetched |
| `exit(code)` / `abort()` | stop the program with an exit code |

`http_get` is synchronous inside WASM, so `runSource` first scans the
source for `http_get("...")` literals and prefetches them with
`fetch`; the host call then serves the cache. That is the only network
traffic, and only to URLs written in the user's own program.

## Why an assembler and a subset compiler?

Two facts about the current backend (read from
`lateralus_lang/codegen/wasm.py`):

1. `lateralus wasm` emits **WAT text**, and browsers cannot assemble
   WAT natively — hence the small assembler for the emitted subset
   (imports, memory, globals, data, exported functions, flat bodies,
   structured control flow with labels).
2. `compile_to_wasm(source)` is currently a **stub**: it ignores the
   source and emits a `main` that returns 0, importing only
   `ltl_println_i64` / `ltl_println_f64`. There is also no Lateralus
   compiler compiled to WASM yet, so arbitrary source cannot be
   compiled in-browser today.

So the playground ships a compiler for a numeric/println subset
(`fn main`, `let`/assignment, integer arithmetic, string/integer/float
`println`, `println(http_get("url"))`, `return`) that generates the
same WAT shape, assembles it, and runs it — end to end, offline.
Anything outside the subset throws a named `UnsupportedError` instead
of being simulated. When the full compiler is available as WASM,
`runSource` is the single seam to swap: compile with it, then
`runWat` / `runWasmBytes` and the host shim stay unchanged.

## Wiring into the existing playground

In `docs/website/playground/index.html`, add before `</body>`:

```html
<script src="wasm-runtime.js"></script>
<script src="playground-wiring.js"></script>
```

and replace the `fetch('/api/run', ...)` path in `runCode()` with:

```js
return LateralusWasmPlayground.run(editor.value, output);
```

The `simulateRun` fallback can then be deleted.
