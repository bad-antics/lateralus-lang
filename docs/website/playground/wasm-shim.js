// docs/website/playground/wasm-shim.js
// Browser host shim for the Lateralus WASM backend (`lateralus wasm`).
// Maps the env.* host imports declared in lateralus_lang/codegen/wasm.py
// (HOST_IMPORTS) to JS callbacks: println -> output pane, http_get -> fetch.
(function (global) {
    'use strict';

    // Must stay in sync with HOST_IMPORTS in lateralus_lang/codegen/wasm.py.
    var HOST_IMPORTS = [
        { module: 'env', field: 'ltl_println_i64', params: ['i64'], result: null },
        { module: 'env', field: 'ltl_println_f64', params: ['f64'], result: null },
        { module: 'env', field: 'ltl_println_str', params: ['i32'], result: null },
        { module: 'env', field: 'ltl_http_get', params: ['i32'], result: 'i32' },
    ];

    // Scratch region used to hand http_get response bodies back to wasm.
    var SCRATCH_PTR = 0x8000;
    var SCRATCH_SIZE = 0x8000;

    var decoder = new TextDecoder('utf-8');
    var encoder = new TextEncoder();

    function resolveMemory(memory) {
        return typeof memory === 'function' ? memory() : memory;
    }

    function readCString(memory, ptr) {
        var bytes = new Uint8Array(memory.buffer);
        var end = ptr;
        while (end < bytes.length && bytes[end] !== 0) end++;
        return decoder.decode(bytes.subarray(ptr, end));
    }

    function writeCString(memory, ptr, text) {
        var bytes = new Uint8Array(memory.buffer);
        var encoded = encoder.encode(text);
        if (ptr + encoded.length + 1 > bytes.length) {
            throw new RangeError('wasm linear memory full');
        }
        bytes.set(encoded, ptr);
        bytes[ptr + encoded.length] = 0;
        return ptr + encoded.length + 1;
    }

    function createHostImports(memory, handlers) {
        handlers = handlers || {};
        var print = handlers.print || function () {};
        var httpGet = handlers.httpGet || function () { return ''; };

        return {
            env: {
                ltl_println_i64: function (val) {
                    print(String(val));
                },
                ltl_println_f64: function (val) {
                    print(String(val));
                },
                ltl_println_str: function (ptr) {
                    print(readCString(resolveMemory(memory), ptr));
                },
                ltl_http_get: function (urlPtr) {
                    var mem = resolveMemory(memory);
                    var url = readCString(mem, urlPtr);
                    var body = httpGet(url);
                    if (typeof body !== 'string') body = '';
                    if (body.length > SCRATCH_SIZE - 1) body = body.slice(0, SCRATCH_SIZE - 1);
                    writeCString(mem, SCRATCH_PTR, body);
                    return SCRATCH_PTR;
                },
            },
        };
    }

    function assembleWat(wat, wabtFactory) {
        var factory = wabtFactory || global.wabt;
        if (typeof factory !== 'function') {
            return Promise.reject(new Error('wabt is not loaded'));
        }
        return Promise.resolve(factory()).then(function (wabt) {
            var mod = wabt.parseWat('main.wat', wat);
            var binary = mod.toBinary({});
            mod.destroy();
            return binary.buffer;
        });
    }

    // Instantiate a WAT (or pre-assembled wasm bytes) module and run main().
    // handlers: { print(text), httpGet(url) -> string, onPrint(text) }
    function runWat(wat, options) {
        options = options || {};
        var bytesPromise = options.wasm
            ? Promise.resolve(options.wasm)
            : assembleWat(wat, options.wabt);

        return bytesPromise.then(function (bytes) {
            var lines = [];
            var pending = [];
            var holder = { memory: null };
            var handlers = {
                print: function (text) {
                    lines.push(text);
                    if (options.onPrint) options.onPrint(text);
                },
                httpGet: function (url) {
                    if (options.httpGet) return options.httpGet(url);
                    if (options.httpCache && url in options.httpCache) {
                        return options.httpCache[url];
                    }
                    pending.push(url);
                    return '';
                },
            };
            var imports = createHostImports(function () { return holder.memory; }, handlers);

            return WebAssembly.instantiate(bytes, imports).then(function (result) {
                var instance = result.instance || result;
                holder.memory = instance.exports.memory;
                var ret = 0;
                if (typeof instance.exports.main === 'function') {
                    ret = instance.exports.main();
                }
                return {
                    output: lines,
                    result: ret,
                    pending: pending,
                    exports: Object.keys(instance.exports),
                };
            });
        });
    }

    global.LateralusWasm = {
        HOST_IMPORTS: HOST_IMPORTS,
        SCRATCH_PTR: SCRATCH_PTR,
        SCRATCH_SIZE: SCRATCH_SIZE,
        readCString: readCString,
        writeCString: writeCString,
        createHostImports: createHostImports,
        assembleWat: assembleWat,
        runWat: runWat,
    };
})(typeof window !== 'undefined' ? window : this);
