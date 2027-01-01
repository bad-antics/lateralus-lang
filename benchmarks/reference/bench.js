// Node.js reference implementations matching benchmarks/src/*.ltl exactly.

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

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
};

// ---------------------------------------------------------------------------
// stdlib ingest benchmarks
//
// Pure-JS mirrors of stdlib/{xxhash,lz4,chacha20,aho_corasick,radix_sort}.ltl.
// Inputs and printed outputs are identical to benchmarks/src/stdlib_suite.ltl
// (and to benchmarks/reference/bench.py) so the harness can cross-check them.
// ---------------------------------------------------------------------------

const MASK64 = (1n << 64n) - 1n;
const FNV_OFFSET = 0xcbf29ce484222325n;
const FNV_PRIME = 0x100000001b3n;
const HIT_MOD = 1000000007;

function fnv1a64(buf) {
  let h = FNV_OFFSET;
  for (let i = 0; i < buf.length; i++) {
    h = ((h ^ BigInt(buf[i])) * FNV_PRIME) & MASK64;
  }
  return h;
}

function fnv1a64U32(xs) {
  let h = FNV_OFFSET;
  for (let i = 0; i < xs.length; i++) {
    const v = xs[i];
    h = ((h ^ BigInt(v & 0xff)) * FNV_PRIME) & MASK64;
    h = ((h ^ BigInt((v >>> 8) & 0xff)) * FNV_PRIME) & MASK64;
    h = ((h ^ BigInt((v >>> 16) & 0xff)) * FNV_PRIME) & MASK64;
    h = ((h ^ BigInt((v >>> 24) & 0xff)) * FNV_PRIME) & MASK64;
  }
  return h;
}

function baseBytes() {
  const b = new Uint8Array(1024);
  for (let i = 0; i < 1024; i++) b[i] = (i * 31 + 7) & 0xff;
  return b;
}

function repeatBytes(base, total) {
  let b = base;
  while (b.length < total) {
    const nb = new Uint8Array(b.length * 2);
    nb.set(b, 0);
    nb.set(b, b.length);
    b = nb;
  }
  return b.subarray(0, total);
}

// -- xxHash64 (Cyan4973 spec, 64-bit) ---------------------------------------

const XXH_P1 = 0x9E3779B185EBCA87n;
const XXH_P2 = 0xC2B2AE3D27D4EB4Fn;
const XXH_P3 = 0x165667B19E3779F9n;
const XXH_P4 = 0x85EBCA77C2B2AE63n;
const XXH_P5 = 0x27D4EB2F165667C5n;

function rotl64(v, r) {
  const rr = BigInt(r);
  return ((v << rr) | (v >> (64n - rr))) & MASK64;
}

function xxhRound(acc, inp) {
  acc = (acc + inp * XXH_P2) & MASK64;
  acc = rotl64(acc, 31);
  return (acc * XXH_P1) & MASK64;
}

function xxhMerge(acc, val) {
  val = xxhRound(0n, val);
  acc ^= val;
  return (acc * XXH_P1 + XXH_P4) & MASK64;
}

function readU64LE(buf, i) {
  return BigInt(buf[i]) | (BigInt(buf[i + 1]) << 8n) | (BigInt(buf[i + 2]) << 16n)
    | (BigInt(buf[i + 3]) << 24n) | (BigInt(buf[i + 4]) << 32n) | (BigInt(buf[i + 5]) << 40n)
    | (BigInt(buf[i + 6]) << 48n) | (BigInt(buf[i + 7]) << 56n);
}

function readU32LE(buf, i) {
  return BigInt((buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)) >>> 0);
}

function xxhash64(buf, seed = 0n) {
  const n = buf.length;
  let i = 0;
  let h;
  if (n >= 32) {
    let v1 = (seed + XXH_P1 + XXH_P2) & MASK64;
    let v2 = (seed + XXH_P2) & MASK64;
    let v3 = seed & MASK64;
    let v4 = (seed - XXH_P1) & MASK64;
    while (i + 32 <= n) {
      v1 = xxhRound(v1, readU64LE(buf, i));
      v2 = xxhRound(v2, readU64LE(buf, i + 8));
      v3 = xxhRound(v3, readU64LE(buf, i + 16));
      v4 = xxhRound(v4, readU64LE(buf, i + 24));
      i += 32;
    }
    h = (rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18)) & MASK64;
    h = xxhMerge(h, v1);
    h = xxhMerge(h, v2);
    h = xxhMerge(h, v3);
    h = xxhMerge(h, v4);
  } else {
    h = (seed + XXH_P5) & MASK64;
  }
  h = (h + BigInt(n)) & MASK64;
  while (i + 8 <= n) {
    const k1 = xxhRound(0n, readU64LE(buf, i));
    h = rotl64(h ^ k1, 27);
    h = (h * XXH_P1 + XXH_P4) & MASK64;
    i += 8;
  }
  if (i + 4 <= n) {
    h ^= (readU32LE(buf, i) * XXH_P1) & MASK64;
    h = rotl64(h, 23);
    h = (h * XXH_P2 + XXH_P3) & MASK64;
    i += 4;
  }
  while (i < n) {
    h ^= (BigInt(buf[i]) * XXH_P5) & MASK64;
    h = (rotl64(h, 11) * XXH_P1) & MASK64;
    i += 1;
  }
  h ^= h >> 33n;
  h = (h * XXH_P2) & MASK64;
  h ^= h >> 29n;
  h = (h * XXH_P3) & MASK64;
  h ^= h >> 32n;
  return h;
}

// -- LZ4 block format (mirrors stdlib/lz4.ltl) ------------------------------

const LZ4_MINMATCH = 4;
const LZ4_HASH_BITS = 12;
const LZ4_HASH_SIZE = 4096;
const LZ4_HASH_MASK = 4095;
const LZ4_MF_LIMIT = 12;
const LZ4_LAST_LITS = 5;
const LZ4_MAXD = 65535;

function lz4Hash4(buf, i) {
  const v = buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24);
  return (Math.imul(v, 2654435761) >>> (32 - LZ4_HASH_BITS)) & LZ4_HASH_MASK;
}

function lz4Compress(src) {
  const n = src.length;
  const out = [];

  function emitLen(v) {
    while (v >= 255) { out.push(255); v -= 255; }
    out.push(v);
  }

  let anchor = 0;
  let i = 0;
  if (n < LZ4_MF_LIMIT + LZ4_LAST_LITS) {
    const litLen = n;
    if (litLen >= 15) { out.push(0xf0); emitLen(litLen - 15); }
    else { out.push((litLen << 4) & 0xff); }
    for (let k = 0; k < n; k++) out.push(src[k]);
    return Uint8Array.from(out);
  }
  const htab = new Int32Array(LZ4_HASH_SIZE).fill(-1);
  const endLimit = n - LZ4_MF_LIMIT - LZ4_LAST_LITS;
  while (i <= endLimit) {
    const hv = lz4Hash4(src, i);
    const refPos = htab[hv];
    htab[hv] = i;
    if (refPos >= 0 && i - refPos <= LZ4_MAXD
        && src[refPos] === src[i]
        && src[refPos + 1] === src[i + 1]
        && src[refPos + 2] === src[i + 2]
        && src[refPos + 3] === src[i + 3]) {
      let mlen = 4;
      while (i + mlen < n - LZ4_LAST_LITS && src[refPos + mlen] === src[i + mlen]) mlen++;
      const litLen = i - anchor;
      const mlenT = mlen - LZ4_MINMATCH;
      const tLit = litLen > 15 ? 15 : litLen;
      const tM = mlenT > 15 ? 15 : mlenT;
      out.push(((tLit << 4) | tM) & 0xff);
      if (litLen >= 15) emitLen(litLen - 15);
      for (let k2 = 0; k2 < litLen; k2++) out.push(src[anchor + k2]);
      const off = i - refPos;
      out.push(off & 0xff);
      out.push((off >> 8) & 0xff);
      if (mlenT >= 15) emitLen(mlenT - 15);
      i += mlen;
      anchor = i;
    } else {
      i++;
    }
  }
  const litLen = n - anchor;
  if (litLen >= 15) { out.push(0xf0); emitLen(litLen - 15); }
  else { out.push((litLen << 4) & 0xff); }
  for (let k3 = 0; k3 < litLen; k3++) out.push(src[anchor + k3]);
  return Uint8Array.from(out);
}

function lz4Decompress(src) {
  const n = src.length;
  const out = [];
  let i = 0;
  while (i < n) {
    const tok = src[i];
    i++;
    let litLen = (tok >> 4) & 0x0f;
    if (litLen === 15) {
      for (;;) {
        const b = src[i]; i++;
        litLen += b;
        if (b !== 255) break;
      }
    }
    for (let k = 0; k < litLen; k++) out.push(src[i + k]);
    i += litLen;
    if (i >= n) return Uint8Array.from(out);
    const off = src[i] | (src[i + 1] << 8);
    i += 2;
    let mlen = tok & 0x0f;
    if (mlen === 15) {
      for (;;) {
        const b2 = src[i]; i++;
        mlen += b2;
        if (b2 !== 255) break;
      }
    }
    mlen += LZ4_MINMATCH;
    const start = out.length - off;
    for (let m = 0; m < mlen; m++) out.push(out[start + m]);
  }
  return Uint8Array.from(out);
}

// -- ChaCha20 (RFC 8439, mirrors stdlib/chacha20.ltl) -----------------------

function rotl32(v, r) {
  v = v >>> 0;
  return ((v << r) | (v >>> (32 - r))) >>> 0;
}

function ccReadU32LE(buf, i) {
  return (buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)) >>> 0;
}

function ccQuarterRound(s, a, b, c, d) {
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 16);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 12);
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 8);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 7);
}

function chacha20Block(key, nonce, counter) {
  const s = new Uint32Array([
    0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
    ccReadU32LE(key, 0), ccReadU32LE(key, 4), ccReadU32LE(key, 8), ccReadU32LE(key, 12),
    ccReadU32LE(key, 16), ccReadU32LE(key, 20), ccReadU32LE(key, 24), ccReadU32LE(key, 28),
    counter >>> 0,
    ccReadU32LE(nonce, 0), ccReadU32LE(nonce, 4), ccReadU32LE(nonce, 8),
  ]);
  const w = new Uint32Array(s);
  for (let r = 0; r < 10; r++) {
    ccQuarterRound(w, 0, 4, 8, 12);
    ccQuarterRound(w, 1, 5, 9, 13);
    ccQuarterRound(w, 2, 6, 10, 14);
    ccQuarterRound(w, 3, 7, 11, 15);
    ccQuarterRound(w, 0, 5, 10, 15);
    ccQuarterRound(w, 1, 6, 11, 12);
    ccQuarterRound(w, 2, 7, 8, 13);
    ccQuarterRound(w, 3, 4, 9, 14);
  }
  const out = new Uint8Array(64);
  for (let k = 0; k < 16; k++) {
    const v = (w[k] + s[k]) >>> 0;
    out[k * 4] = v & 0xff;
    out[k * 4 + 1] = (v >>> 8) & 0xff;
    out[k * 4 + 2] = (v >>> 16) & 0xff;
    out[k * 4 + 3] = (v >>> 24) & 0xff;
  }
  return out;
}

function chacha20Xor(key, nonce, initialCounter, data) {
  const n = data.length;
  const out = new Uint8Array(n);
  let i = 0;
  let counter = initialCounter;
  while (i < n) {
    const ks = chacha20Block(key, nonce, counter);
    const take = n - i < 64 ? n - i : 64;
    for (let j = 0; j < take; j++) out[i + j] = data[i + j] ^ ks[j];
    i += 64;
    counter++;
  }
  return out;
}

// -- Aho-Corasick (mirrors stdlib/aho_corasick.ltl) -------------------------

function acNewNode(auto) {
  auto.goto.push(new Map());
  auto.fail.push(0);
  auto.output.push([]);
}

function ahoBuild(patterns) {
  const auto = { goto: [], fail: [], output: [], patterns };
  acNewNode(auto);
  for (let pi = 0; pi < patterns.length; pi++) {
    const p = patterns[pi];
    let node = 0;
    for (let j = 0; j < p.length; j++) {
      const c = p.charCodeAt(j);
      const children = auto.goto[node];
      if (children.has(c)) {
        node = children.get(c);
      } else {
        acNewNode(auto);
        const newId = auto.goto.length - 1;
        auto.goto[node].set(c, newId);
        node = newId;
      }
    }
    auto.output[node].push(pi);
  }
  const queue = [];
  for (const [, child] of auto.goto[0]) {
    auto.fail[child] = 0;
    queue.push(child);
  }
  let qi = 0;
  while (qi < queue.length) {
    const u = queue[qi]; qi++;
    for (const [c, v] of Array.from(auto.goto[u])) {
      queue.push(v);
      let f = auto.fail[u];
      while (f > 0 && !auto.goto[f].has(c)) f = auto.fail[f];
      let fallback = 0;
      if (auto.goto[f].has(c) && auto.goto[f].get(c) !== v) fallback = auto.goto[f].get(c);
      auto.fail[v] = fallback;
      auto.output[v] = auto.output[v].concat(auto.output[fallback]);
    }
  }
  return auto;
}

function ahoFindAll(auto, text) {
  const hits = [];
  let node = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    while (node > 0 && !auto.goto[node].has(c)) node = auto.fail[node];
    if (auto.goto[node].has(c)) node = auto.goto[node].get(c);
    const outs = auto.output[node];
    for (let j = 0; j < outs.length; j++) hits.push([outs[j], i + 1]);
  }
  return hits;
}

// -- LSD radix sort for u32 (mirrors stdlib/radix_sort.ltl) -----------------

function radixSortU32(xs) {
  let cur = Uint32Array.from(xs);
  for (const shift of [0, 8, 16, 24]) {
    const counts = new Int32Array(256);
    for (let i = 0; i < cur.length; i++) counts[(cur[i] >>> shift) & 0xff]++;
    let total = 0;
    for (let b = 0; b < 256; b++) {
      const c = counts[b];
      counts[b] = total;
      total += c;
    }
    const out = new Uint32Array(cur.length);
    for (let i = 0; i < cur.length; i++) {
      const v = cur[i];
      const k = (v >>> shift) & 0xff;
      out[counts[k]] = v;
      counts[k]++;
    }
    cur = out;
  }
  return cur;
}

function makeTextChunk() {
  const alphabet = "abcdefghijklmnoqrstuvwxyz0123456789";
  const nAlpha = alphabet.length;
  const parts = [];
  let st = 12345;
  for (let seg = 0; seg < 16; seg++) {
    for (let j = 0; j < 59; j++) {
      st = (Math.imul(st, 1103515245) + 12345) & 0x7fffffff;
      parts.push(alphabet[st % nAlpha]);
    }
    parts.push("p" + String((seg * 61) % 1000).padStart(4, "0"));
  }
  return parts.join("");
}

function benchXxhash64() {
  const buf = repeatBytes(baseBytes(), 2097152);
  return xxhash64(buf, 0n).toString();
}

function benchLz4() {
  const data = repeatBytes(baseBytes(), 4194304);
  const packed = lz4Compress(data);
  const back = lz4Decompress(packed);
  return `clen=${packed.length} dlen=${back.length} `
    + `fnv_c=${fnv1a64(packed)} fnv_d=${fnv1a64(back)}`;
}

function benchChacha20() {
  const key = repeatBytes(Uint8Array.from([1, 2, 3, 4, 5, 6, 7, 8]), 32);
  const nonce = repeatBytes(Uint8Array.from([9, 10, 11, 12]), 12);
  const data = repeatBytes(baseBytes(), 1048576);
  const ct = chacha20Xor(key, nonce, 1, data);
  return `len=${ct.length} fnv=${fnv1a64(ct)}`;
}

function benchAhoCorasick() {
  const pats = [];
  for (let i = 0; i < 1000; i++) pats.push("p" + String(i).padStart(4, "0"));
  const auto = ahoBuild(pats);
  let text = makeTextChunk();
  while (text.length < 1048576) text = text + text;
  const hits = ahoFindAll(auto, text);
  let acc = 0;
  for (const [pid, end] of hits) {
    acc = (acc * 131 + pid) % HIT_MOD;
    acc = (acc * 131 + end) % HIT_MOD;
  }
  return `hits=${hits.length} hash=${acc}`;
}

function benchRadixSortU32() {
  const n = 100000;
  const xs = new Uint32Array(n);
  let x = 12345;
  for (let i = 0; i < n; i++) {
    x = (Math.imul(x, 1103515245) + 12345) >>> 0;
    xs[i] = x;
  }
  const ordered = radixSortU32(xs);
  return `n=${ordered.length} fnv=${fnv1a64U32(ordered)} `
    + `min=${ordered[0]} max=${ordered[n - 1]}`;
}

Object.assign(benchmarks, {
  xxhash64: benchXxhash64,
  lz4: benchLz4,
  chacha20: benchChacha20,
  aho_corasick: benchAhoCorasick,
  radix_sort_u32: benchRadixSortU32,
});

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
