// playground-wiring.js - connects the playground editor to the WASM
// runtime (wasm-runtime.js). Original work, MIT-licensed.
//
// Integration into docs/website/playground/index.html:
//   1. Add before the closing </body> tag:
//        <script src="wasm-runtime.js"></script>
//        <script src="playground-wiring.js"></script>
//   2. Replace the fetch('/api/run', ...) path in runCode() with:
//        return LateralusWasmPlayground.run(editor.value, output);
//      The simulated-output fallback can then be deleted: unsupported
//      programs report exactly that, and code never leaves the machine
//      (the only network traffic possible is an http_get URL written
//      in the user's own program, prefetched before instantiation).

(function (root, factory) {
  const api = factory(root);
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.LateralusWasmPlayground = api;
    if (root.document) {
      root.document.addEventListener('DOMContentLoaded', function () {
        const editor = root.document.getElementById('editor');
        const output = root.document.getElementById('output');
        const runButton = root.document.getElementById('runBtn');
        if (editor && output && runButton &&
            runButton.dataset.wasmWired !== '1') {
          api.attach({ editor: editor, output: output, runButton: runButton });
        }
      });
    }
  }
})(typeof window !== 'undefined' ? window : null, function (root) {
  'use strict';

  function runtime() {
    if (root && root.LateralusWasm) return root.LateralusWasm;
    if (typeof require !== 'undefined') return require('./wasm-runtime.js');
    throw new Error('wasm-runtime.js must be loaded before playground-wiring.js');
  }

  // Runs source in-browser and renders into the output element.
  // Returns the runtime result, or null after rendering an error.
  async function run(code, outputElement, options) {
    const started = Date.now();
    outputElement.textContent = 'Compiling to WASM (in your browser)...';
    try {
      const result = await runtime().runSource(code, options || {});
      const lines = result.output.slice();
      lines.push('');
      lines.push('[wasm] exited ' + result.exitCode + ' in ' +
                 (Date.now() - started) + 'ms - code never left this machine');
      outputElement.textContent = lines.join('\n');
      return result;
    } catch (err) {
      outputElement.textContent =
        'WASM playground: ' + err.message + '\n' +
        '(nothing was sent to a server; unsupported programs are ' +
        'reported, not simulated)';
      return null;
    }
  }

  function attach(elements) {
    const editor = elements.editor;
    const output = elements.output;
    const runButton = elements.runButton;
    runButton.dataset.wasmWired = '1';
    runButton.addEventListener('click', function () {
      run(editor.value, output, elements.options);
    });
    editor.addEventListener('keydown', function (event) {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        run(editor.value, output, elements.options);
      }
    });
    return { run: function () { return run(editor.value, output, elements.options); } };
  }

  return { run: run, attach: attach };
});
