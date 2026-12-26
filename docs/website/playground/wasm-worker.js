// wasm-worker.js — Lateralus playground: compile + run entirely in-browser.
//
// Flow (no server, no /api/run):
//   1. load Pyodide once (CDN)
//   2. unpack lateralus_bundle.zip (pure-Python lateralus_lang compiler)
//   3. on {code}: compile_to_wasm → encode_module → WebAssembly.instantiate
//      with host shims (println → output lines, http_get → fetch, pow → Math.pow)
//   4. postMessage({output, ms}) or {error}
//
// String convention: i32 pointer into exported linear memory, NUL-terminated
// (the same convention codegen/wasm.py emits via add_string_constant).

/* global importScripts, loadPyodide */

let pyodideReady = null;

// Host-reserved scratch region for http_get responses (top of page 0;
// compiler string data grows from offset 64 upward — demos stay well below).
const HOST_SCRATCH = 0xFE00;
const HOST_SCRATCH_END = 0x10000;

function boot() {
  if (!pyodideReady) {
    pyodideReady = (async () => {
      importScripts('https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js');
      const py = await loadPyodide({
        indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/',
      });
      const resp = await fetch('lateralus_bundle.zip');
      if (!resp.ok) throw new Error('bundle fetch failed: HTTP ' + resp.status);
      const zipBytes = new Uint8Array(await resp.arrayBuffer());
      py.FS.writeFile('/tmp/lateralus_bundle.zip', zipBytes);
      py.runPython(`
import sys, zipfile
zipfile.ZipFile('/tmp/lateralus_bundle.zip').extractall('/tmp/lateralus_pkg')
sys.path.insert(0, '/tmp/lateralus_pkg')
`);
      py.runPython('import lateralus_lang.codegen.wasm'); // smoke check
      return py;
    })();
  }
  return pyodideReady;
}

function readCString(memory, ptr) {
  const view = new Uint8Array(memory.buffer);
  let s = '';
  for (let i = ptr; i < view.length && view[i] !== 0; i++) {
    s += String.fromCharCode(view[i]);
  }
  return s;
}

function writeScratch(memory, text) {
  const bytes = new TextEncoder().encode(text);
  const view = new Uint8Array(memory.buffer);
  const room = HOST_SCRATCH_END - HOST_SCRATCH - 1;
  const n = Math.min(bytes.length, room);
  view.set(bytes.subarray(0, n), HOST_SCRATCH);
  view[HOST_SCRATCH + n] = 0;
  return HOST_SCRATCH;
}

async function compileAndRun(code) {
  const py = await boot();
  py.globals.set('SOURCE_CODE', code);
  const wasmBytes = py.runPython(
    'from lateralus_lang.codegen.wasm import compile_to_wasm\n' +
    'from lateralus_lang.codegen.wasm_binary import encode_module\n' +
    'encode_module(compile_to_wasm(SOURCE_CODE, strict=True))'
  );
  const bytes = wasmBytes instanceof Uint8Array ? wasmBytes : new Uint8Array(wasmBytes);

  const output = [];
  let instance = null;
  const imports = {
    env: {
      ltl_println_i64: (v) => output.push(String(v)),
      ltl_println_f64: (v) => output.push(String(v)),
      ltl_println_str: (ptr) => output.push(readCString(instance.exports.memory, ptr)),
      ltl_pow: (a, b) => Math.pow(a, b),
      http_get: (urlPtr) => {
        const url = readCString(instance.exports.memory, urlPtr);
        try {
          const xhr = new XMLHttpRequest();
          xhr.open('GET', url, false); // sync is fine inside a worker
          xhr.send();
          return writeScratch(instance.exports.memory, xhr.responseText || '');
        } catch (e) {
          return writeScratch(instance.exports.memory, '');
        }
      },
    },
  };

  const result = await WebAssembly.instantiate(bytes, imports);
  instance = result.instance;
  const ret = instance.exports.main();
  return { output, ret: ret === undefined ? null : Number(ret) };
}

self.onmessage = async (ev) => {
  const { id, code } = ev.data || {};
  const t0 = Date.now();
  try {
    const { output, ret } = await compileAndRun(code);
    self.postMessage({ id, output, ret, ms: Date.now() - t0 });
  } catch (e) {
    self.postMessage({
      id,
      error: String((e && e.message) || e),
      ms: Date.now() - t0,
    });
  }
};
