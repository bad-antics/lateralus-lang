// wasm-runtime.js - browser runtime shim for the Lateralus WASM backend.
//
// Original work, MIT-licensed (same licence as the Lateralus project).
//
// What this provides, with no server round-trip for user code:
//   1. Host imports (`env.*`) mapping the WASM backend's host calls to
//      JavaScript: ltl_println_i64 / ltl_println_f64 (the imports the
//      current backend emits), println(ptr, len) / print(ptr, len) for
//      string output from linear memory, and http_get(url, out) backed
//      by an async prefetch cache (WASM host calls are synchronous, so
//      URLs found in the source are fetched before instantiation).
//   2. A small assembler for the WAT subset the backend emits
//      (imports, memory, globals, data segments, exported functions,
//      flat instruction bodies), because browsers cannot assemble WAT
//      natively and `lateralus wasm` currently outputs WAT text.
//   3. A compiler for a numeric/println subset of Lateralus source to
//      that same WAT, so the playground runs end to end in-browser
//      until the full compiler itself is shipped as WASM. Anything
//      outside the subset fails with a clear message; code is never
//      sent to a server as a fallback.
//
// Works in browsers (window.LateralusWasm) and Node (module.exports),
// which is how the tests in tests/ exercise it.

(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.LateralusWasm = api;
  }
})(typeof window !== 'undefined' ? window : null, function () {
  'use strict';

  class UnsupportedError extends Error {
    constructor(message) {
      super(message);
      this.name = 'UnsupportedError';
    }
  }

  class ExitError extends Error {
    constructor(code) {
      super('program exited with code ' + code);
      this.name = 'ExitError';
      this.code = code;
    }
  }

  // ------------------------------------------------------------------
  // Host imports
  // ------------------------------------------------------------------

  function createRuntime(options) {
    const opts = options || {};
    const output = [];
    const onOutput = opts.onOutput || function (line) { output.push(line); };
    const httpCache = opts.httpCache || new Map();
    const fetchImpl = opts.fetchImpl ||
      (typeof fetch !== 'undefined' ? fetch : null);
    let memory = null;

    function readString(ptr, len) {
      if (!memory) throw new Error('host call before memory was bound');
      const bytes = new Uint8Array(memory.buffer, ptr, len);
      return new TextDecoder('utf-8').decode(bytes);
    }

    function writeString(ptr, cap, text) {
      if (!memory) throw new Error('host call before memory was bound');
      const bytes = new TextEncoder().encode(text);
      const n = Math.min(bytes.length, cap);
      new Uint8Array(memory.buffer, ptr, n).set(bytes.subarray(0, n));
      return n;
    }

    const env = {
      // Imports emitted by lateralus_lang/codegen/wasm.py today.
      ltl_println_i64: function (value) { onOutput(String(value)); },
      ltl_println_f64: function (value) { onOutput(String(value)); },
      // String host calls for the wider ABI.
      println: function (ptr, len) { onOutput(readString(ptr, len)); },
      print: function (ptr, len) { onOutput(readString(ptr, len)); },
      ltl_println_str: function (ptr, len) { onOutput(readString(ptr, len)); },
      // http_get(urlPtr, urlLen, outPtr, outCap) -> bytes written,
      // or -1 when the URL was not prefetched (see prefetchHttp).
      http_get: function (urlPtr, urlLen, outPtr, outCap) {
        const url = readString(urlPtr, urlLen);
        if (!httpCache.has(url)) return -1;
        return writeString(outPtr, outCap, httpCache.get(url));
      },
      exit: function (code) { throw new ExitError(code); },
      abort: function () { throw new ExitError(1); },
    };

    async function prefetchHttp(urls) {
      for (const url of urls) {
        if (httpCache.has(url)) continue;
        if (!fetchImpl) {
          throw new UnsupportedError(
            'http_get needs fetch, which is unavailable here: ' + url);
        }
        const response = await fetchImpl(url);
        httpCache.set(url, await response.text());
      }
    }

    return {
      imports: { env: env },
      output: output,
      httpCache: httpCache,
      prefetchHttp: prefetchHttp,
      bindMemory: function (mem) { memory = mem; },
      readString: readString,
    };
  }

  function httpUrlsInSource(source) {
    const urls = [];
    const re = /http_get\(\s*"([^"]+)"/g;
    let m;
    while ((m = re.exec(source)) !== null) urls.push(m[1]);
    return urls;
  }

  // ------------------------------------------------------------------
  // WAT subset assembler
  // ------------------------------------------------------------------

  function tokenizeWat(wat) {
    const tokens = [];
    let i = 0;
    while (i < wat.length) {
      const c = wat[i];
      if (c === ';' && wat[i + 1] === ';') {
        while (i < wat.length && wat[i] !== '\n') i++;
      } else if (/\s/.test(c)) {
        i++;
      } else if (c === '(' || c === ')') {
        tokens.push(c);
        i++;
      } else if (c === '"') {
        let j = i + 1;
        let s = '';
        while (j < wat.length && wat[j] !== '"') {
          if (wat[j] === '\\') { s += wat[j] + wat[j + 1]; j += 2; }
          else { s += wat[j]; j++; }
        }
        tokens.push({ string: s });
        i = j + 1;
      } else {
        let j = i;
        while (j < wat.length && !/[\s()]/.test(wat[j])) j++;
        tokens.push(wat.slice(i, j));
        i = j;
      }
    }
    return tokens;
  }

  function parseSexpr(tokens) {
    let pos = 0;
    function parseOne() {
      const tok = tokens[pos++];
      if (tok === '(') {
        const list = [];
        while (tokens[pos] !== ')') {
          if (pos >= tokens.length) throw new UnsupportedError('unbalanced WAT');
          list.push(parseOne());
        }
        pos++; // consume ')'
        return list;
      }
      return tok;
    }
    const forms = [];
    while (pos < tokens.length) forms.push(parseOne());
    return forms;
  }

  function decodeWatString(s) {
    const bytes = [];
    for (let i = 0; i < s.length; i++) {
      if (s[i] === '\\') {
        const esc = s.slice(i + 1, i + 3);
        if (/^[0-9a-fA-F]{2}$/.test(esc)) {
          bytes.push(parseInt(esc, 16));
          i += 2;
        } else if (s[i + 1] === 'n') { bytes.push(10); i++; }
        else if (s[i + 1] === 't') { bytes.push(9); i++; }
        else if (s[i + 1] === 'r') { bytes.push(13); i++; }
        else { bytes.push(s.charCodeAt(i + 1)); i++; }
      } else {
        const encoded = new TextEncoder().encode(s[i]);
        for (const b of encoded) bytes.push(b);
      }
    }
    return bytes;
  }

  function uleb(n) {
    const out = [];
    let v = BigInt(n);
    do {
      let byte = Number(v & 0x7fn);
      v >>= 7n;
      if (v !== 0n) byte |= 0x80;
      out.push(byte);
    } while (v !== 0n);
    return out;
  }

  function sleb(n) {
    const out = [];
    let v = BigInt(n);
    let more = true;
    while (more) {
      let byte = Number(v & 0x7fn);
      v >>= 7n;
      if ((v === 0n && (byte & 0x40) === 0) ||
          (v === -1n && (byte & 0x40) !== 0)) {
        more = false;
      } else {
        byte |= 0x80;
      }
      out.push(byte);
    }
    return out;
  }

  function section(id, payload) {
    return [id].concat(uleb(payload.length), payload);
  }

  function vec(items) {
    let out = uleb(items.length);
    for (const item of items) out = out.concat(item);
    return out;
  }

  function nameBytes(s) {
    const encoded = Array.from(new TextEncoder().encode(s));
    return uleb(encoded.length).concat(encoded);
  }

  const TYPE_CODES = { i32: 0x7f, i64: 0x7e, f32: 0x7d, f64: 0x7c };

  const OPCODES = {
    'unreachable': 0x00, 'nop': 0x01, 'block': 0x02, 'loop': 0x03,
    'if': 0x04, 'else': 0x05, 'end': 0x0b, 'br': 0x0c, 'br_if': 0x0d,
    'return': 0x0f, 'call': 0x10, 'drop': 0x1a, 'select': 0x1b,
    'local.get': 0x20, 'local.set': 0x21, 'local.tee': 0x22,
    'global.get': 0x23, 'global.set': 0x24,
    'i32.load': 0x28, 'i64.load': 0x29, 'f64.load': 0x2b,
    'i32.load8_u': 0x2d, 'i32.store': 0x36, 'i64.store': 0x37,
    'f64.store': 0x39, 'i32.store8': 0x3a,
    'i32.eqz': 0x45, 'i32.eq': 0x46, 'i32.ne': 0x47, 'i32.lt_s': 0x48,
    'i32.gt_s': 0x4a, 'i32.le_s': 0x4c, 'i32.ge_s': 0x4e,
    'i64.eqz': 0x50, 'i64.eq': 0x51, 'i64.ne': 0x52, 'i64.lt_s': 0x53,
    'i64.gt_s': 0x55, 'i64.le_s': 0x57, 'i64.ge_s': 0x59,
    'f64.eq': 0x61, 'f64.ne': 0x62, 'f64.lt': 0x63, 'f64.gt': 0x64,
    'f64.le': 0x65, 'f64.ge': 0x66,
    'i32.add': 0x6a, 'i32.sub': 0x6b, 'i32.mul': 0x6c,
    'i32.div_s': 0x6d, 'i32.rem_s': 0x6f, 'i32.and': 0x71,
    'i32.or': 0x72, 'i32.xor': 0x73, 'i32.shl': 0x74, 'i32.shr_s': 0x75,
    'i64.add': 0x7c, 'i64.sub': 0x7d, 'i64.mul': 0x7e,
    'i64.div_s': 0x7f, 'i64.rem_s': 0x81, 'i64.and': 0x83,
    'i64.or': 0x84, 'i64.xor': 0x85, 'i64.shl': 0x86, 'i64.shr_s': 0x87,
    'f64.abs': 0x99, 'f64.neg': 0x9a, 'f64.sqrt': 0x9f,
    'f64.add': 0xa0, 'f64.sub': 0xa1, 'f64.mul': 0xa2, 'f64.div': 0xa3,
    'i32.wrap_i64': 0xa7, 'i64.extend_i32_s': 0xac,
    'i64.trunc_f64_s': 0xb0, 'f64.convert_i32_s': 0xb2,
    'f64.convert_i64_s': 0xb9,
  };
  const MEMORY_OPS = new Set([
    'i32.load', 'i64.load', 'f64.load', 'i32.load8_u',
    'i32.store', 'i64.store', 'f64.store', 'i32.store8',
  ]);

  function assembleWat(wat) {
    const forms = parseSexpr(tokenizeWat(wat));
    if (forms.length !== 1 || !Array.isArray(forms[0]) || forms[0][0] !== 'module') {
      throw new UnsupportedError('expected a single (module ...) WAT form');
    }
    const fields = forms[0].slice(1).filter(function (f) {
      return !(typeof f === 'string' && f[0] === '$'); // module name
    });

    const types = [];
    const typeIndex = new Map();
    function typeFor(params, results) {
      const key = params.join(',') + '->' + results.join(',');
      if (!typeIndex.has(key)) {
        typeIndex.set(key, types.length);
        types.push({ params: params, results: results });
      }
      return typeIndex.get(key);
    }

    const imports = [];       // {module, name, kind, typeIdx / limits}
    const funcs = [];         // defined functions
    const funcIndex = new Map();
    const globals = [];
    const globalIndex = new Map();
    const exportsList = [];
    const dataSegments = [];
    let memory = null;
    let startFunc = null;

    function parseSignature(parts) {
      const params = [];
      const paramNames = [];
      const results = [];
      for (const part of parts) {
        if (Array.isArray(part) && part[0] === 'param') {
          const rest = part.slice(1);
          if (typeof rest[0] === 'string' && rest[0][0] === '$') {
            paramNames.push(rest[0]);
            params.push(rest[1]);
          } else {
            for (const t of rest) { paramNames.push(null); params.push(t); }
          }
        } else if (Array.isArray(part) && part[0] === 'result') {
          for (const t of part.slice(1)) results.push(t);
        }
      }
      return { params: params, paramNames: paramNames, results: results };
    }

    // First pass: declarations, so calls can resolve any function.
    for (const field of fields) {
      if (!Array.isArray(field)) continue;
      const head = field[0];
      if (head === 'import') {
        const mod = field[1].string;
        const nm = field[2].string;
        const desc = field[3];
        if (desc[0] === 'func') {
          const sig = parseSignature(desc.slice(1));
          const id = desc.find(function (p) {
            return typeof p === 'string' && p[0] === '$';
          });
          funcIndex.set(id, imports.filter(function (i) {
            return i.kind === 'func';
          }).length);
          imports.push({ module: mod, name: nm, kind: 'func',
                         typeIdx: typeFor(sig.params, sig.results) });
        } else if (desc[0] === 'memory') {
          const nums = desc.slice(1).filter(function (p) {
            return typeof p === 'string' && /^[0-9]+$/.test(p);
          }).map(Number);
          imports.push({ module: mod, name: nm, kind: 'memory',
                         min: nums[0] || 1, max: nums[1] });
          memory = { imported: true };
        } else {
          throw new UnsupportedError('unsupported import kind: ' + desc[0]);
        }
      } else if (head === 'func') {
        const rest = field.slice(1);
        let id = null;
        let exportName = null;
        const sigParts = [];
        const locals = [];
        const body = [];
        for (const part of rest) {
          if (typeof part === 'string' && part[0] === '$' && id === null &&
              body.length === 0 && sigParts.length === 0) {
            id = part;
          } else if (Array.isArray(part) && part[0] === 'export') {
            exportName = part[1].string;
          } else if (Array.isArray(part) &&
                     (part[0] === 'param' || part[0] === 'result')) {
            sigParts.push(part);
          } else if (Array.isArray(part) && part[0] === 'local') {
            const lr = part.slice(1);
            if (typeof lr[0] === 'string' && lr[0][0] === '$') {
              locals.push({ name: lr[0], type: lr[1] });
            } else {
              for (const t of lr) locals.push({ name: null, type: t });
            }
          } else if (Array.isArray(part) && part[0] === 'type') {
            // Explicit type reference; signature still parsed inline.
          } else {
            body.push(part);
          }
        }
        const sig = parseSignature(sigParts);
        const importedFuncs = imports.filter(function (i) {
          return i.kind === 'func';
        }).length;
        if (id) funcIndex.set(id, importedFuncs + funcs.length);
        if (exportName) {
          exportsList.push({ name: exportName, kind: 0,
                             index: importedFuncs + funcs.length });
        }
        funcs.push({ id: id, sig: sig, locals: locals, body: body,
                     typeIdx: typeFor(sig.params, sig.results) });
      } else if (head === 'memory') {
        let exportName = null;
        const nums = [];
        for (const part of field.slice(1)) {
          if (Array.isArray(part) && part[0] === 'export') {
            exportName = part[1].string;
          } else if (typeof part === 'string' && /^[0-9]+$/.test(part)) {
            nums.push(Number(part));
          }
        }
        memory = { min: nums[0] || 1, max: nums[1] };
        if (exportName) exportsList.push({ name: exportName, kind: 2, index: 0 });
      } else if (head === 'global') {
        const rest = field.slice(1);
        let id = null;
        let exportName = null;
        let type = null;
        let mutable = false;
        let init = null;
        for (const part of rest) {
          if (typeof part === 'string' && part[0] === '$') id = part;
          else if (Array.isArray(part) && part[0] === 'export') {
            exportName = part[1].string;
          } else if (Array.isArray(part) && part[0] === 'mut') {
            mutable = true;
            type = part[1];
          } else if (typeof part === 'string' && TYPE_CODES[part]) {
            type = part;
          } else if (Array.isArray(part)) {
            init = part;
          }
        }
        if (id) globalIndex.set(id, globals.length);
        if (exportName) {
          exportsList.push({ name: exportName, kind: 3, index: globals.length });
        }
        globals.push({ type: type, mutable: mutable, init: init });
      } else if (head === 'export') {
        const nm = field[1].string;
        const desc = field[2];
        if (desc[0] === 'func') {
          exportsList.push({ name: nm, kind: 0, index: null, funcId: desc[1] });
        } else if (desc[0] === 'memory') {
          exportsList.push({ name: nm, kind: 2, index: 0 });
        } else if (desc[0] === 'global') {
          exportsList.push({ name: nm, kind: 3, index: null, globalId: desc[1] });
        }
      } else if (head === 'data') {
        const offsetForm = field[1];
        const offset = Number(offsetForm[1]);
        let bytes = [];
        for (const part of field.slice(2)) {
          if (part && typeof part === 'object') {
            bytes = bytes.concat(decodeWatString(part.string));
          }
        }
        dataSegments.push({ offset: offset, bytes: bytes });
      } else if (head === 'start') {
        startFunc = field[1];
      } else if (head === 'type') {
        // Types are rebuilt from inline signatures.
      } else {
        throw new UnsupportedError('unsupported WAT field: ' + head);
      }
    }

    for (const exp of exportsList) {
      if (exp.funcId) exp.index = funcIndex.get(exp.funcId);
      if (exp.globalId) exp.index = globalIndex.get(exp.globalId);
      if (exp.index === undefined || exp.index === null) {
        throw new UnsupportedError('export of unknown name: ' + exp.name);
      }
    }

    function encodeBody(fn) {
      const localIndex = new Map();
      fn.sig.paramNames.forEach(function (nm, idx) {
        if (nm) localIndex.set(nm, idx);
      });
      fn.locals.forEach(function (local, idx) {
        if (local.name) {
          localIndex.set(local.name, fn.sig.params.length + idx);
        }
      });
      const code = [];
      const labels = [];
      const body = fn.body;
      let i = 0;
      function resolveIndex(map, token, what) {
        if (typeof token === 'string' && token[0] === '$') {
          if (!map.has(token)) {
            throw new UnsupportedError('unknown ' + what + ': ' + token);
          }
          return map.get(token);
        }
        return Number(token);
      }
      while (i < body.length) {
        const instr = body[i++];
        if (Array.isArray(instr)) {
          throw new UnsupportedError(
            'folded WAT instructions are outside the assembler subset');
        }
        if (instr === 'i32.const' || instr === 'i64.const') {
          code.push(instr === 'i32.const' ? 0x41 : 0x42);
          for (const b of sleb(BigInt(body[i++]))) code.push(b);
        } else if (instr === 'f64.const') {
          code.push(0x44);
          const buf = new DataView(new ArrayBuffer(8));
          buf.setFloat64(0, Number(body[i++]), true);
          for (let k = 0; k < 8; k++) code.push(buf.getUint8(k));
        } else if (instr === 'f32.const') {
          code.push(0x43);
          const buf = new DataView(new ArrayBuffer(4));
          buf.setFloat32(0, Number(body[i++]), true);
          for (let k = 0; k < 4; k++) code.push(buf.getUint8(k));
        } else if (instr === 'call') {
          code.push(0x10);
          for (const b of uleb(resolveIndex(funcIndex, body[i++], 'function'))) {
            code.push(b);
          }
        } else if (instr.indexOf('local.') === 0) {
          code.push(OPCODES[instr]);
          for (const b of uleb(resolveIndex(localIndex, body[i++], 'local'))) {
            code.push(b);
          }
        } else if (instr.indexOf('global.') === 0) {
          code.push(OPCODES[instr]);
          for (const b of uleb(resolveIndex(globalIndex, body[i++], 'global'))) {
            code.push(b);
          }
        } else if (instr === 'block' || instr === 'loop' || instr === 'if') {
          code.push(OPCODES[instr]);
          let label = null;
          if (typeof body[i] === 'string' && body[i][0] === '$') label = body[i++];
          if (Array.isArray(body[i]) && body[i][0] === 'result') {
            const t = body[i++][1];
            code.push(TYPE_CODES[t]);
          } else {
            code.push(0x40); // void block type
          }
          labels.push(label);
        } else if (instr === 'else') {
          code.push(0x05);
        } else if (instr === 'end') {
          code.push(0x0b);
          labels.pop();
        } else if (instr === 'br' || instr === 'br_if') {
          code.push(OPCODES[instr]);
          const target = body[i++];
          let depth;
          if (typeof target === 'string' && target[0] === '$') {
            const at = labels.lastIndexOf(target);
            if (at < 0) throw new UnsupportedError('unknown label: ' + target);
            depth = labels.length - 1 - at;
          } else {
            depth = Number(target);
          }
          for (const b of uleb(depth)) code.push(b);
        } else if (MEMORY_OPS.has(instr)) {
          code.push(OPCODES[instr]);
          let align = 0;
          let offset = 0;
          while (typeof body[i] === 'string' &&
                 (body[i].indexOf('offset=') === 0 ||
                  body[i].indexOf('align=') === 0)) {
            const parts = body[i++].split('=');
            if (parts[0] === 'offset') offset = Number(parts[1]);
            else align = Math.log2(Number(parts[1]));
          }
          for (const b of uleb(align)) code.push(b);
          for (const b of uleb(offset)) code.push(b);
        } else if (OPCODES[instr] !== undefined) {
          code.push(OPCODES[instr]);
        } else {
          throw new UnsupportedError('unsupported WAT instruction: ' + instr);
        }
      }
      code.push(0x0b); // end of function
      // Local declarations, run-length encoded by type.
      const localDecls = [];
      for (const local of fn.locals) {
        const last = localDecls[localDecls.length - 1];
        if (last && last.type === local.type) last.count++;
        else localDecls.push({ count: 1, type: local.type });
      }
      let declBytes = uleb(localDecls.length);
      for (const decl of localDecls) {
        declBytes = declBytes.concat(uleb(decl.count), [TYPE_CODES[decl.type]]);
      }
      const bodyBytes = declBytes.concat(code);
      return uleb(bodyBytes.length).concat(bodyBytes);
    }

    const bytes = [0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00];

    if (types.length) {
      const payload = vec(types.map(function (t) {
        return [0x60]
          .concat(uleb(t.params.length),
                  t.params.map(function (p) { return TYPE_CODES[p]; }),
                  uleb(t.results.length),
                  t.results.map(function (p) { return TYPE_CODES[p]; }));
      }));
      bytes.push.apply(bytes, section(1, payload));
    }
    if (imports.length) {
      const payload = vec(imports.map(function (imp) {
        let desc;
        if (imp.kind === 'func') desc = [0x00].concat(uleb(imp.typeIdx));
        else if (imp.max !== undefined) desc = [0x02, 0x01].concat(uleb(imp.min), uleb(imp.max));
        else desc = [0x02, 0x00].concat(uleb(imp.min));
        return nameBytes(imp.module).concat(nameBytes(imp.name), desc);
      }));
      bytes.push.apply(bytes, section(2, payload));
    }
    if (funcs.length) {
      bytes.push.apply(bytes, section(3, vec(funcs.map(function (fn) {
        return uleb(fn.typeIdx);
      }))));
    }
    if (memory && !memory.imported) {
      const limits = memory.max !== undefined
        ? [0x01].concat(uleb(memory.min), uleb(memory.max))
        : [0x00].concat(uleb(memory.min));
      bytes.push.apply(bytes, section(5, vec([limits])));
    }
    if (globals.length) {
      const payload = vec(globals.map(function (g) {
        let init;
        if (!g.init) init = [0x42, 0x00];
        else if (g.init[0] === 'i64.const') init = [0x42].concat(sleb(BigInt(g.init[1])));
        else if (g.init[0] === 'i32.const') init = [0x41].concat(sleb(BigInt(g.init[1])));
        else throw new UnsupportedError('unsupported global initializer');
        return [TYPE_CODES[g.type], g.mutable ? 0x01 : 0x00]
          .concat(init, [0x0b]);
      }));
      bytes.push.apply(bytes, section(6, payload));
    }
    if (exportsList.length) {
      const payload = vec(exportsList.map(function (exp) {
        return nameBytes(exp.name).concat([exp.kind], uleb(exp.index));
      }));
      bytes.push.apply(bytes, section(7, payload));
    }
    if (startFunc) {
      bytes.push.apply(bytes, section(8, uleb(funcIndex.get(startFunc))));
    }
    if (funcs.length) {
      bytes.push.apply(bytes, section(10, vec(funcs.map(encodeBody))));
    }
    if (dataSegments.length) {
      const payload = vec(dataSegments.map(function (seg) {
        return [0x00, 0x41].concat(sleb(seg.offset), [0x0b],
                                   uleb(seg.bytes.length), seg.bytes);
      }));
      bytes.push.apply(bytes, section(11, payload));
    }
    return new Uint8Array(bytes);
  }

  // ------------------------------------------------------------------
  // Running modules
  // ------------------------------------------------------------------

  async function runWasmBytes(bytes, options) {
    const runtime = createRuntime(options);
    if (options && options.prefetchUrls) {
      await runtime.prefetchHttp(options.prefetchUrls);
    }
    // Supply env.memory if the module imports one.
    const module = await WebAssembly.compile(bytes);
    const needsMemory = WebAssembly.Module.imports(module).some(function (imp) {
      return imp.kind === 'memory';
    });
    if (needsMemory) {
      runtime.imports.env.memory = new WebAssembly.Memory({ initial: 1 });
      runtime.bindMemory(runtime.imports.env.memory);
    }
    const instance = await WebAssembly.instantiate(module, runtime.imports);
    if (instance.exports.memory) runtime.bindMemory(instance.exports.memory);
    const entry = instance.exports.main || instance.exports._start;
    if (!entry) {
      throw new UnsupportedError('module exports neither main nor _start');
    }
    let result = null;
    let exitCode = 0;
    try {
      result = entry();
    } catch (err) {
      if (err instanceof ExitError) exitCode = err.code;
      else throw err;
    }
    return {
      output: runtime.output,
      outputText: runtime.output.join('\n'),
      result: result,
      exitCode: exitCode,
      instance: instance,
    };
  }

  async function runWat(wat, options) {
    return runWasmBytes(assembleWat(wat), options);
  }

  // ------------------------------------------------------------------
  // Lateralus subset compiler (source -> WAT)
  //
  // Supported: fn main() { ... } containing let / assignment,
  // println / print of a string literal, an integer expression, a
  // float expression, or http_get("url"), and return. Integer
  // expressions: literals, variables, + - * / %, parentheses, unary -.
  // Everything else throws UnsupportedError naming the construct.
  // ------------------------------------------------------------------

  function stripComments(source) {
    let out = '';
    let inString = false;
    for (let i = 0; i < source.length; i++) {
      const c = source[i];
      if (inString) {
        out += c;
        if (c === '\\') { out += source[++i] || ''; }
        else if (c === '"') inString = false;
      } else if (c === '"') {
        inString = true;
        out += c;
      } else if (c === '/' && source[i + 1] === '/') {
        while (i < source.length && source[i] !== '\n') i++;
        out += '\n';
      } else {
        out += c;
      }
    }
    return out;
  }

  function decodeSourceString(raw) {
    return raw.replace(/\\(.)/g, function (_, c) {
      if (c === 'n') return '\n';
      if (c === 't') return '\t';
      if (c === 'r') return '\r';
      return c;
    });
  }

  function compileToWat(source) {
    const clean = stripComments(source);
    const mainMatch = clean.match(/fn\s+main\s*\(\s*\)\s*\{/);
    let body;
    if (mainMatch) {
      const start = mainMatch.index + mainMatch[0].length;
      let depth = 1;
      let i = start;
      while (i < clean.length && depth > 0) {
        if (clean[i] === '{') depth++;
        else if (clean[i] === '}') depth--;
        i++;
      }
      body = clean.slice(start, i - 1);
    } else if (/^\s*(let|println|print|return)\b/.test(clean)) {
      body = clean;
    } else {
      throw new UnsupportedError(
        'WASM playground subset needs fn main() { ... }');
    }

    const strings = [];
    let nextOffset = 1024;
    function internString(text) {
      const bytes = new TextEncoder().encode(text);
      const entry = { offset: nextOffset, bytes: bytes };
      strings.push(entry);
      nextOffset += bytes.length + 1;
      return entry;
    }
    const httpBuffer = 8192;
    const httpBufferCap = 4096;

    const locals = new Map();
    function declareLocal(name) {
      if (!locals.has(name)) locals.set(name, locals.size);
      return name;
    }

    // Expression compiler: emits flat WAT instruction lines.
    function compileExpr(expr) {
      const tokens = [];
      let i = 0;
      while (i < expr.length) {
        const c = expr[i];
        if (/\s/.test(c)) { i++; continue; }
        const num = expr.slice(i).match(/^[0-9]+(\.[0-9]+)?/);
        if (num) {
          tokens.push({ kind: 'num', value: num[0],
                        isFloat: num[0].indexOf('.') >= 0 });
          i += num[0].length;
          continue;
        }
        const ident = expr.slice(i).match(/^[A-Za-z_][A-Za-z0-9_]*/);
        if (ident) {
          tokens.push({ kind: 'ident', value: ident[0] });
          i += ident[0].length;
          continue;
        }
        if ('+-*/%()'.indexOf(c) >= 0) {
          tokens.push({ kind: c });
          i++;
          continue;
        }
        throw new UnsupportedError(
          'unsupported character in expression: ' + c);
      }
      let pos = 0;
      const lines = [];
      let sawFloat = false;
      function peek() { return tokens[pos]; }
      function parsePrimary() {
        const tok = tokens[pos++];
        if (!tok) throw new UnsupportedError('unexpected end of expression');
        if (tok.kind === 'num') {
          if (tok.isFloat) {
            sawFloat = true;
            lines.push('f64.const ' + tok.value);
          } else {
            lines.push('i64.const ' + tok.value);
          }
        } else if (tok.kind === 'ident') {
          if (!locals.has(tok.value)) {
            throw new UnsupportedError('unknown variable: ' + tok.value);
          }
          lines.push('local.get $' + tok.value);
        } else if (tok.kind === '(') {
          parseSum();
          if (!peek() || peek().kind !== ')') {
            throw new UnsupportedError('missing closing parenthesis');
          }
          pos++;
        } else if (tok.kind === '-') {
          lines.push('i64.const 0');
          parsePrimary();
          lines.push('i64.sub');
        } else {
          throw new UnsupportedError('unexpected token in expression');
        }
      }
      function parseProduct() {
        parsePrimary();
        while (peek() && (peek().kind === '*' || peek().kind === '/' ||
               peek().kind === '%')) {
          const op = tokens[pos++].kind;
          parsePrimary();
          lines.push(op === '*' ? 'i64.mul'
                     : op === '/' ? 'i64.div_s' : 'i64.rem_s');
        }
      }
      function parseSum() {
        parseProduct();
        while (peek() && (peek().kind === '+' || peek().kind === '-')) {
          const op = tokens[pos++].kind;
          parseProduct();
          lines.push(op === '+' ? 'i64.add' : 'i64.sub');
        }
      }
      parseSum();
      if (pos !== tokens.length) {
        throw new UnsupportedError('could not parse whole expression: ' + expr);
      }
      return { lines: lines, isFloat: sawFloat };
    }

    const instructions = [];
    const statements = body
      .split(/\n|;/)
      .map(function (s) { return s.trim(); })
      .filter(function (s) { return s.length > 0; });

    for (const stmt of statements) {
      let m;
      if ((m = stmt.match(/^let\s+(?:mut\s+)?([A-Za-z_]\w*)\s*(?::\s*\w+\s*)?=\s*(.+)$/))) {
        const compiled = compileExpr(m[2]);
        declareLocal(m[1]);
        instructions.push.apply(instructions, compiled.lines);
        instructions.push('local.set $' + m[1]);
      } else if ((m = stmt.match(/^(?:println|print)\s*\(\s*"((?:[^"\\]|\\.)*)"\s*\)$/))) {
        const text = decodeSourceString(m[1]);
        if (/\{[^}]*\}/.test(text)) {
          throw new UnsupportedError(
            'string interpolation is outside the WASM playground subset');
        }
        const entry = internString(text);
        instructions.push('i32.const ' + entry.offset);
        instructions.push('i32.const ' + entry.bytes.length);
        instructions.push('call $println');
      } else if ((m = stmt.match(/^(?:println|print)\s*\(\s*http_get\(\s*"([^"]+)"\s*\)\s*\)$/))) {
        const url = internString(m[1]);
        declareLocal('__http_len');
        instructions.push('i32.const ' + url.offset);
        instructions.push('i32.const ' + url.bytes.length);
        instructions.push('i32.const ' + httpBuffer);
        instructions.push('i32.const ' + httpBufferCap);
        instructions.push('call $http_get');
        instructions.push('local.set $__http_len');
        instructions.push('i32.const ' + httpBuffer);
        instructions.push('local.get $__http_len');
        instructions.push('call $println');
      } else if ((m = stmt.match(/^(?:println|print)\s*\((.+)\)$/))) {
        const compiled = compileExpr(m[1]);
        instructions.push.apply(instructions, compiled.lines);
        instructions.push(compiled.isFloat
          ? 'call $ltl_println_f64' : 'call $ltl_println_i64');
      } else if ((m = stmt.match(/^return\s+(.+)$/))) {
        const compiled = compileExpr(m[1]);
        instructions.push.apply(instructions, compiled.lines);
        instructions.push('return');
      } else if ((m = stmt.match(/^([A-Za-z_]\w*)\s*=\s*(.+)$/))) {
        if (!locals.has(m[1])) {
          throw new UnsupportedError('assignment to undeclared variable: ' + m[1]);
        }
        const compiled = compileExpr(m[2]);
        instructions.push.apply(instructions, compiled.lines);
        instructions.push('local.set $' + m[1]);
      } else {
        throw new UnsupportedError(
          'unsupported in WASM playground subset: ' + stmt.slice(0, 60));
      }
    }

    const localDecls = Array.from(locals.keys()).map(function (nm) {
      return '    (local $' + nm + ' ' +
        (nm === '__http_len' ? 'i32' : 'i64') + ')';
    });
    const dataDecls = strings.map(function (entry) {
      const escaped = Array.from(entry.bytes).map(function (b) {
        return '\\' + b.toString(16).padStart(2, '0');
      }).join('');
      return '  (data (i32.const ' + entry.offset + ') "' + escaped + '")';
    });

    return [
      '(module ;; lateralus-playground',
      '  (import "env" "ltl_println_i64" (func $ltl_println_i64 (param i64)))',
      '  (import "env" "ltl_println_f64" (func $ltl_println_f64 (param f64)))',
      '  (import "env" "println" (func $println (param i32 i32)))',
      '  (import "env" "http_get" (func $http_get (param i32 i32 i32 i32) (result i32)))',
      '  (memory (export "memory") 1)',
    ].concat(dataDecls, [
      '  (func $main (export "main") (result i64)',
    ], localDecls,
      instructions.map(function (line) { return '    ' + line; }),
      [
        '    i64.const 0',
        '  )',
        ')',
      ]).join('\n');
  }

  async function runSource(source, options) {
    const opts = Object.assign({}, options);
    opts.prefetchUrls = httpUrlsInSource(source);
    const wat = compileToWat(source);
    const result = await runWat(wat, opts);
    result.wat = wat;
    return result;
  }

  return {
    UnsupportedError: UnsupportedError,
    ExitError: ExitError,
    createRuntime: createRuntime,
    assembleWat: assembleWat,
    compileToWat: compileToWat,
    runWasmBytes: runWasmBytes,
    runWat: runWat,
    runSource: runSource,
    httpUrlsInSource: httpUrlsInSource,
  };
});
