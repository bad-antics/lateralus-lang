// Tests for the WASM playground runtime shim.
// Run: node --test tests/wasm_playground.test.mjs
// No network: http_get is served from a mock cache / mock fetch.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const wasm = require('../docs/website/playground/wasm-runtime.js');
const wiring = require('../docs/website/playground/playground-wiring.js');

test('assembles and runs backend-shaped WAT (ltl_println_i64 import)', async () => {
  const wat = `(module ;; lateralus_module
  (import "env" "ltl_println_i64" (func $ltl_println_i64 (param $val i64) ))
  (import "env" "ltl_println_f64" (func $ltl_println_f64 (param $val f64) ))
  (func $main (export "main")  (result i64)
    i64.const 42
    call $ltl_println_i64
    i64.const 0
    return
  )
)`;
  const result = await wasm.runWat(wat);
  assert.deepEqual(result.output, ['42']);
  assert.equal(result.exitCode, 0);
});

test('string println reads linear memory; data segments assemble', async () => {
  const wat = `(module
  (import "env" "println" (func $println (param i32 i32)))
  (memory (export "memory") 1)
  (data (i32.const 64) "hello wasm\\00")
  (func $main (export "main") (result i64)
    i32.const 64
    i32.const 10
    call $println
    i64.const 7
  )
)`;
  const result = await wasm.runWat(wat);
  assert.deepEqual(result.output, ['hello wasm']);
  assert.equal(result.result, 7n);
});

test('control flow: loop with labels sums 1..10', async () => {
  const wat = `(module
  (import "env" "ltl_println_i64" (func $p (param i64)))
  (func $main (export "main") (result i64)
    (local $i i64)
    (local $sum i64)
    i64.const 1
    local.set $i
    block $done
      loop $again
        local.get $i
        i64.const 10
        i64.gt_s
        br_if $done
        local.get $sum
        local.get $i
        i64.add
        local.set $sum
        local.get $i
        i64.const 1
        i64.add
        local.set $i
        br $again
      end
    end
    local.get $sum
    call $p
    i64.const 0
  )
)`;
  const result = await wasm.runWat(wat);
  assert.deepEqual(result.output, ['55']);
});

test('compileToWat + runSource: hello, let, arithmetic', async () => {
  const source = `fn main() {
    println("Hello from Lateralus WASM!")
    let answer = 6 * 7
    println(answer)
    println((100 - 58) % 9)
}`;
  const result = await wasm.runSource(source);
  assert.deepEqual(result.output, ['Hello from Lateralus WASM!', '42', '6']);
  assert.match(result.wat, /\(module/);
  assert.match(result.wat, /ltl_println_i64/);
});

test('http_get is prefetched and served from cache, no live network', async () => {
  const seen = [];
  const source = `fn main() {
    println(http_get("https://example.invalid/data.txt"))
}`;
  const result = await wasm.runSource(source, {
    fetchImpl: async (url) => {
      seen.push(url);
      return { text: async () => 'cached-body' };
    },
  });
  assert.deepEqual(seen, ['https://example.invalid/data.txt']);
  assert.deepEqual(result.output, ['cached-body']);
});

test('unsupported source fails clearly instead of simulating output', async () => {
  await assert.rejects(
    wasm.runSource('fn main() { for i in range(3) { println(i) } }'),
    /unsupported in WASM playground subset/);
  assert.throws(
    () => wasm.compileToWat('import std::io\nfn main() { println("x {y}") }'),
    /interpolation/);
});

test('unsupported WAT instruction is rejected by the assembler', () => {
  assert.throws(
    () => wasm.assembleWat('(module (func $main (export "main") v128.const))'),
    /unsupported WAT instruction/);
});

test('wiring renders output and errors into a fake DOM, no server call', async () => {
  const editor = {
    value: 'fn main() { println(1 + 2) }',
    listeners: {},
    addEventListener(name, fn) { this.listeners[name] = fn; },
  };
  const output = { textContent: '' };
  const runButton = {
    dataset: {},
    listeners: {},
    addEventListener(name, fn) { this.listeners[name] = fn; },
  };
  const attached = wiring.attach({ editor, output, runButton });
  assert.equal(runButton.dataset.wasmWired, '1');
  const result = await attached.run();
  assert.deepEqual(result.output, ['3']);
  assert.match(output.textContent, /code never left this machine/);

  editor.value = 'fn main() { while true { } }';
  const failed = await attached.run();
  assert.equal(failed, null);
  assert.match(output.textContent, /nothing was sent to a server/);
});
