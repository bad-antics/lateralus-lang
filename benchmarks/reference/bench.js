// Node.js reference implementations matching benchmarks/src/*.ltl exactly.

// ── stdlib suite: deterministic xorshift32 input generator ─────────────
// Bit-exact with the generator used in benchmarks/src/stdlib_*.ltl and
// benchmarks/reference/bench.py.
function xorshift32(x) {
  x = (x ^ (x << 13)) >>> 0;
  x = (x ^ (x >>> 17)) >>> 0;
  x = (x ^ (x << 5)) >>> 0;
  return x >>> 0;
}

function fib(n) {
  if (n < 2) return n;
  return fib(n - 1) + fib(n - 2);
}

function sieve(n) {
  const isPrime = new Uint8Array(n + 1);
  isPrime.fill(1);
  isPrime[0] = 0;
  isPrime[1] = 0;
  for (let p = 2; p * p <= n; p++) {
    if (isPrime[p]) {
      for (let j = p * p; j <= n; j += p) isPrime[j] = 0;
    }
  }
  let count = 0;
  for (let i = 0; i <= n; i++) if (isPrime[i]) count++;
  return count;
}

function mandelbrot(width, height, maxIter) {
  let total = 0;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const cx = -2.0 + (x / width) * 3.0;
      const cy = -1.5 + (y / height) * 3.0;
      let zx = 0.0, zy = 0.0, i = 0;
      while (i < maxIter) {
        const zx2 = zx * zx, zy2 = zy * zy;
        if (zx2 + zy2 > 4.0) break;
        const newZx = zx2 - zy2 + cx;
        zy = 2.0 * zx * zy + cy;
        zx = newZx;
        i++;
      }
      total += i;
    }
  }
  return total;
}

function nbody(nBodies, iterations) {
  const xs = [0.0, 4.84, 8.34, 12.89, 15.37];
  const ys = [0.0, 1.16, 4.12, 11.73, 25.92];
  const vxs = [0.0, 0.00166, 0.00277, 0.00296, 0.00268];
  const vys = [0.0, 0.00769, 0.00499, 0.00237, 0.00150];
  const ms = [39.47, 0.0377, 0.113, 0.0349, 0.0534];
  for (let it = 0; it < iterations; it++) {
    for (let i = 0; i < nBodies; i++) {
      for (let j = i + 1; j < nBodies; j++) {
        const dx = xs[i] - xs[j];
        const dy = ys[i] - ys[j];
        const d2 = dx * dx + dy * dy + 0.0001;
        const d = Math.sqrt(d2);
        const mag = 0.01 / (d2 * d);
        vxs[i] -= dx * ms[j] * mag;
        vys[i] -= dy * ms[j] * mag;
        vxs[j] += dx * ms[i] * mag;
        vys[j] += dy * ms[i] * mag;
      }
    }
    for (let k = 0; k < nBodies; k++) {
      xs[k] += 0.01 * vxs[k];
      ys[k] += 0.01 * vys[k];
    }
  }
  return xs.reduce((a, b) => a + b, 0) + ys.reduce((a, b) => a + b, 0);
}

function makeTree(depth) {
  if (depth === 0) return 0;
  return { left: makeTree(depth - 1), right: makeTree(depth - 1) };
}
function checkTree(node) {
  if (node === 0) return 1;
  return 1 + checkTree(node.left) + checkTree(node.right);
}

// ── stdlib suite reference implementations ─────────────────────────────
// Each one mirrors the vendored stdlib algorithm in
// benchmarks/src/stdlib_*.ltl bit-for-bit, using only Node built-ins
// (pure-JS xxhash / lz4 / chacha20 implementations).

// --- XXH64 (canonical, matches stdlib/xxhash.ltl) ----------------------
const _M64 = 0xFFFFFFFFFFFFFFFFn;
const _XXH_P1 = 0x9E3779B185EBCA87n;
const _XXH_P2 = 0xC2B2AE3D27D4EB4Fn;
const _XXH_P3 = 0x165667B19E3779F9n;
const _XXH_P4 = 0x85EBCA77C2B2AE63n;
const _XXH_P5 = 0x27D4EB2F165667C5n;

function _xxhRd64(b, i) {
  let v = 0n;
  for (let k = 7; k >= 0; k--) v = (v << 8n) | BigInt(b[i + k]);
  return v;
}
function _xxhRd32(b, i) {
  return BigInt(b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24)) & 0xFFFFFFFFn;
}
function _xxhRotl(v, r) {
  return ((v << BigInt(r)) | (v >> BigInt(64 - r))) & _M64;
}
function _xxhRound(acc, inp) {
  acc = (acc + (inp * _XXH_P2 & _M64)) & _M64;
  acc = _xxhRotl(acc, 31);
  return acc * _XXH_P1 & _M64;
}
function _xxhMerge(acc, val) {
  val = _xxhRound(0n, val);
  acc ^= val;
  return (acc * _XXH_P1 + _XXH_P4) & _M64;
}

function xxhash64Stdlib() {
  const n = 2097152;
  const data = new Uint8Array(n);
  let s = 0x1A2B3C4D;
  for (let i = 0; i < n; i++) {
    s = xorshift32(s);
    data[i] = s & 0xFF;
  }
  let i = 0, h;
  if (n >= 32) {
    let v1 = (_XXH_P1 + _XXH_P2) & _M64;
    let v2 = _XXH_P2;
    let v3 = 0n;
    let v4 = (0n - _XXH_P1) & _M64;
    while (i + 32 <= n) {
      v1 = _xxhRound(v1, _xxhRd64(data, i));
      v2 = _xxhRound(v2, _xxhRd64(data, i + 8));
      v3 = _xxhRound(v3, _xxhRd64(data, i + 16));
      v4 = _xxhRound(v4, _xxhRd64(data, i + 24));
      i += 32;
    }
    h = (_xxhRotl(v1, 1) + _xxhRotl(v2, 7) + _xxhRotl(v3, 12) + _xxhRotl(v4, 18)) & _M64;
    h = _xxhMerge(h, v1);
    h = _xxhMerge(h, v2);
    h = _xxhMerge(h, v3);
    h = _xxhMerge(h, v4);
  } else {
    h = _XXH_P5;
  }
  h = (h + BigInt(n)) & _M64;
  while (i + 8 <= n) {
    h = _xxhRotl(h ^ _xxhRound(0n, _xxhRd64(data, i)), 27);
    h = (h * _XXH_P1 + _XXH_P4) & _M64;
    i += 8;
  }
  if (i + 4 <= n) {
    h ^= _xxhRd32(data, i) * _XXH_P1 & _M64;
    h = _xxhRotl(h, 23);
    h = (h * _XXH_P2 + _XXH_P3) & _M64;
    i += 4;
  }
  while (i < n) {
    h ^= BigInt(data[i]) * _XXH_P5 & _M64;
    h = _xxhRotl(h, 11) * _XXH_P1 & _M64;
    i += 1;
  }
  h ^= h >> 33n;
  h = h * _XXH_P2 & _M64;
  h ^= h >> 29n;
  h = h * _XXH_P3 & _M64;
  h ^= h >> 32n;
  return h;
}

// --- LZ4 block compress + decompress round-trip ------------------------
const _LZ4_MINMATCH = 4;
const _LZ4_MAXD = 65535;
const _LZ4_MF_LIMIT = 12;
const _LZ4_LAST_LITS = 5;

function _lz4Hash(b0, b1, b2, b3) {
  const v = (b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)) >>> 0;
  return (Math.imul(v, 2654435761) >>> 20) & 4095;
}

function lz4Stdlib() {
  const n = 4194304;
  const data = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    if ((i & 255) === 255) {
      data[i] = (i >>> 8) & 0xFF;
    } else {
      const j = i & 4095;
      data[i] = (((j + 1) * 2654435761) / 8192) & 0xFF;  // >> 13, exact in float64
    }
  }
  const out = new Uint8Array(n + 16512);
  let op = 0;
  const htab = new Int32Array(4096).fill(-1);
  let anchor = 0;
  let i = 0;
  const endLimit = n - _LZ4_MF_LIMIT - _LZ4_LAST_LITS;
  while (i <= endLimit) {
    const hv = _lz4Hash(data[i], data[i + 1], data[i + 2], data[i + 3]);
    const refPos = htab[hv];
    htab[hv] = i;
    if (refPos >= 0 && i - refPos <= _LZ4_MAXD &&
        data[refPos] === data[i] && data[refPos + 1] === data[i + 1] &&
        data[refPos + 2] === data[i + 2] && data[refPos + 3] === data[i + 3]) {
      let mlen = 4;
      while (i + mlen < n - _LZ4_LAST_LITS && data[refPos + mlen] === data[i + mlen]) mlen++;
      const litLen = i - anchor;
      const mlenT = mlen - _LZ4_MINMATCH;
      const tLit = litLen > 15 ? 15 : litLen;
      const tM = mlenT > 15 ? 15 : mlenT;
      out[op++] = ((tLit << 4) | tM) & 0xFF;
      if (litLen >= 15) {
        let v = litLen - 15;
        while (v >= 255) { out[op++] = 255; v -= 255; }
        out[op++] = v;
      }
      for (let k = 0; k < litLen; k++) out[op++] = data[anchor + k];
      const off = i - refPos;
      out[op++] = off & 0xFF;
      out[op++] = (off >>> 8) & 0xFF;
      if (mlenT >= 15) {
        let v = mlenT - 15;
        while (v >= 255) { out[op++] = 255; v -= 255; }
        out[op++] = v;
      }
      i += mlen;
      anchor = i;
    } else {
      i += 1;
    }
  }
  const litLen2 = n - anchor;
  if (litLen2 >= 15) {
    out[op++] = 0xF0;
    let v = litLen2 - 15;
    while (v >= 255) { out[op++] = 255; v -= 255; }
    out[op++] = v;
  } else {
    out[op++] = (litLen2 << 4) & 0xFF;
  }
  for (let k = anchor; k < n; k++) out[op++] = data[k];
  const compLen = op;

  const rec = new Uint8Array(n);
  let rp = 0, ip = 0;
  while (ip < compLen) {
    const tok = out[ip++];
    let lit = (tok >>> 4) & 0x0F;
    if (lit === 15) {
      for (;;) {
        const b = out[ip++];
        lit += b;
        if (b !== 255) break;
      }
    }
    for (let k = 0; k < lit; k++) rec[rp++] = out[ip++];
    if (ip >= compLen) break;
    const off = out[ip] | (out[ip + 1] << 8);
    ip += 2;
    let ml = tok & 0x0F;
    if (ml === 15) {
      for (;;) {
        const b = out[ip++];
        ml += b;
        if (b !== 255) break;
      }
    }
    ml += _LZ4_MINMATCH;
    const start = rp - off;
    for (let m = 0; m < ml; m++) rec[rp++] = rec[start + m];
  }
  let ok = rp === n;
  if (ok) {
    for (let c = 0; c < n; c++) {
      if (rec[c] !== data[c]) { ok = false; break; }
    }
  }
  return ok ? compLen : -1;
}

// --- ChaCha20 (RFC 8439, matches stdlib/chacha20.ltl) ------------------
const _CC_KEY = [0x00010203, 0x04050607, 0x08090A0B, 0x0C0D0E0F,
                 0x10111213, 0x14151617, 0x18191A1B, 0x1C1D1E1F];
const _CC_NONCE = [0x11223344, 0x55667788, 0x09ABCDEF];
const _CC_QR = [[0, 4, 8, 12], [1, 5, 9, 13], [2, 6, 10, 14], [3, 7, 11, 15],
                [0, 5, 10, 15], [1, 6, 11, 12], [2, 7, 8, 13], [3, 4, 9, 14]];

function _ccBlock(state) {
  const w = state.slice();
  const rotl = (v, r) => (((v << r) | (v >>> (32 - r))) >>> 0);
  for (let r = 0; r < 10; r++) {
    for (const [a, b, c, d] of _CC_QR) {
      w[a] = (w[a] + w[b]) >>> 0; w[d] = rotl(w[d] ^ w[a], 16);
      w[c] = (w[c] + w[d]) >>> 0; w[b] = rotl(w[b] ^ w[c], 12);
      w[a] = (w[a] + w[b]) >>> 0; w[d] = rotl(w[d] ^ w[a], 8);
      w[c] = (w[c] + w[d]) >>> 0; w[b] = rotl(w[b] ^ w[c], 7);
    }
  }
  return w.map((wi, idx) => (wi + state[idx]) >>> 0);
}

function chacha20Stdlib() {
  const n = 1048576;
  let total = 0;
  let counter = 1;
  let s = 0x0BADF00D;
  for (let blk = 0; blk < n / 64; blk++) {
    const state = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
      .concat(_CC_KEY, [counter >>> 0], _CC_NONCE);
    const ks = _ccBlock(state);
    for (const w of ks) {
      for (const shift of [0, 8, 16, 24]) {
        s = xorshift32(s);
        total += (s & 0xFF) ^ ((w >>> shift) & 0xFF);
      }
    }
    counter++;
  }
  return total;
}

// --- Aho-Corasick (matches stdlib/aho_corasick.ltl) --------------------
const _AC_NP = 1000;
const _AC_PLEN = 8;
const _AC_TEXTN = 1048576;

function _acPatternByte(k, j) {
  let s = (0xF00DFACE ^ Math.imul(k, 2654435761)) >>> 0;
  for (let t = 0; t <= j; t++) s = xorshift32(s);
  return 97 + (s % 26);
}

function ahoCorasickStdlib() {
  const np = _AC_NP, plen = _AC_PLEN, tn = _AC_TEXTN;
  const patterns = [];
  for (let k = 0; k < np; k++) {
    const p = [];
    for (let j = 0; j < plen; j++) p.push(_acPatternByte(k, j));
    patterns.push(p);
  }
  const text = new Int32Array(tn);
  let s = 0x5EED5EED;
  for (let i = 0; i < tn; i++) {
    s = xorshift32(s);
    text[i] = 97 + (s % 26);
  }
  for (let k = 0; k < np; k++)
    for (let j = 0; j < plen; j++)
      text[k * 1000 + j] = patterns[k][j];

  const gotoT = [new Map()];
  const fail = [0];
  const output = [[]];
  for (let pi = 0; pi < np; pi++) {
    let node = 0;
    for (const c of patterns[pi]) {
      let nxt = gotoT[node].get(c);
      if (nxt === undefined) {
        nxt = gotoT.length;
        gotoT.push(new Map());
        fail.push(0);
        output.push([]);
        gotoT[node].set(c, nxt);
      }
      node = nxt;
    }
    output[node].push(pi);
  }
  let queue = [...gotoT[0].values()];
  for (const child of queue) fail[child] = 0;
  while (queue.length > 0) {
    const next = [];
    for (const u of queue) {
      for (const [c, v] of gotoT[u]) {
        next.push(v);
        let f = fail[u];
        while (f > 0 && !gotoT[f].has(c)) f = fail[f];
        const g = gotoT[f].get(c);
        let fb = 0;
        if (g !== undefined && g !== v) fb = g;
        fail[v] = fb;
        output[v] = output[v].concat(output[fb]);
      }
    }
    queue = next;
  }

  let hits = 0;
  let node = 0;
  for (let i = 0; i < tn; i++) {
    const c = text[i];
    while (node > 0 && !gotoT[node].has(c)) node = fail[node];
    const nxt = gotoT[node].get(c);
    if (nxt !== undefined) node = nxt;
    hits += output[node].length;
  }
  return hits;
}

// --- radix_sort_u32 over 100,000 keys ----------------------------------
function radixSortStdlib() {
  const n = 100000;
  const keys = new Uint32Array(n);
  let s = 0xABCDEF01;
  for (let i = 0; i < n; i++) {
    s = xorshift32(s);
    keys[i] = s >>> 0;
  }
  const ordered = keys.slice().sort();  // typed arrays sort numerically
  const M64 = 0xFFFFFFFFFFFFFFFFn;
  let total = 0n;
  for (let i = 0; i < n; i++) {
    total = (total + BigInt(i + 1) * BigInt(ordered[i])) & M64;
  }
  return total;
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  stdlib_xxhash: xxhash64Stdlib,
  stdlib_lz4: lz4Stdlib,
  stdlib_chacha20: chacha20Stdlib,
  stdlib_aho_corasick: ahoCorasickStdlib,
  stdlib_radix_sort: radixSortStdlib,
};

const name = process.argv[2] || "fib";
console.log(String(benchmarks[name]()));
