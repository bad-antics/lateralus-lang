# Playground — local WASM runtime

The playground compiles and runs `.ltl` code in the browser through the WASM
backend (`lateralus wasm`). User code never leaves the machine.

## Flow

1. `index.html` loads Pyodide from jsDelivr and fetches
   `lateralus_lang/codegen/wasm.py`.
2. `compile_to_wasm(code).to_wat()` runs in Pyodide.
3. `wasm-shim.js` assembles the WAT with `wabt` and instantiates it with the
   host imports declared in `HOST_IMPORTS` (`lateralus_lang/codegen/wasm.py`):

   | import | signature | JS handler |
   |---|---|---|
   | `env.ltl_println_i64` | `(i64) -> ()` | output pane |
   | `env.ltl_println_f64` | `(f64) -> ()` | output pane |
   | `env.ltl_println_str` | `(i32) -> ()` | reads a NUL-terminated UTF-8 string from linear memory |
   | `env.ltl_http_get` | `(i32) -> i32` | reads the URL, writes the body at `SCRATCH_PTR` (`0x8000`) |

4. `main()` runs; printed lines go to the output pane.

## Fallbacks

- No literal `println` output: the client-side simulator renders the example.
- Runtime load failure: the page falls back to `/api/run`.
- The `server run` checkbox forces `/api/run` (opt-in parity path).

CSP: `docs/website/_headers` allows `https://cdn.jsdelivr.net` in `script-src`
and `connect-src`, plus `'wasm-unsafe-eval'`.
