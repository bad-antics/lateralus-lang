// Node.js reference implementations matching benchmarks/src/*.ltl exactly.
//
// Old benches (fib/sieve/mandelbrot/nbody/binary_trees) print a plain number.
// Stdlib benches print one canonical deterministic summary line each —
// byte-identical across the lateralus, lateralus-c99, python and node
// backends (see benchmarks/reference/bench.py for the shared contract:
// xorshift64 PRNG, FNV-1a 64 digests, per-bench seeds).

// ── shared contract ───────────────────────────────────────────────────────

const M64 = (1n << 64n) - 1n;
const M32 = 0xFFFFFFFF;
const FNV_OFF = 0xCBF29CE484222325n;
const FNV_PRIME = 0x100000001B3n;

const SEED_XXH = 0x20261228n;
const SEED_CC = 0x0BADF00DDEADBEEFn;
const SEED_LZ4 = 0x123456789ABCDEF0n;
const SEED_AHO_T = 0x0A4043C0DEn;
const SEED_AHO_P = 0x9E3779B97F4A7C15n;
const KMIX_AHO = 0xD1B54A32D192ED03n;
const SEED_RADIX = 0x0A11CE5EED1234n;

const XXH_P1 = 0x9E3779B185EBCA87n;
const XXH_P2 = 0xC2B2AE3D27D4EB4Fn;
const XXH_P3 = 0x165667B19E3779F9n;
const XXH_P4 = 0x85EBCA77C2B2AE63n;
const XXH_P5 = 0x27D4EB2F165667C5n;

function xsStep(st) {
  st ^= (st << 13n) & M64;
  st ^= st >> 7n;
  st ^= (st << 17n) & M64;
  return st & M64;
}

function byteStream(seed, n) {
  const out = new Uint8Array(n);
  let st = seed;
  for (let i = 0; i < n; i++) {
    st = xsStep(st);
    out[i] = Number(st & 0xFFn);
  }
  return out;
}

function fnvUpd(h, b) {
  return ((h ^ BigInt(b)) * FNV_PRIME) & M64;
}

function fnv64(data) {
  let h = FNV_OFF;
  for (let i = 0; i < data.length; i++) h = fnvUpd(h, data[i]);
  return h;
}

function hex16(v) {
  return "0x" + (v & M64).toString(16).padStart(16, "0");
}

// ── xxhash64 (port of stdlib/xxhash.ltl hash64 — Cyan4973 XXH64) ─────────

function xxhRotl64(v, r) {
  v &= M64;
  return ((v << BigInt(r)) | (v >> BigInt(64 - r))) & M64;
}

function xxhRound(acc, val) {
  acc = (acc + (val * XXH_P2)) & M64;
  acc = xxhRotl64(acc, 31);
  return (acc * XXH_P1) & M64;
}

function xxhMerge(acc, val) {
  val = xxhRound(0n, val);
  acc = (acc ^ val) & M64;
  return ((acc * XXH_P1) + XXH_P4) & M64;
}

function readU64Le(buf, i) {
  let v = 0n;
  for (let k = 7; k >= 0; k--) v = (v << 8n) | BigInt(buf[i + k]);
  return v;
}

function xxh64(buf, seed) {
  seed = BigInt(seed);
  const n = buf.length;
  let i = 0;
  let h;
  if (n >= 32) {
    let v1 = (seed + XXH_P1 + XXH_P2) & M64;
    let v2 = (seed + XXH_P2) & M64;
    let v3 = seed & M64;
    let v4 = (seed - XXH_P1) & M64;
    while (i + 32 <= n) {
      v1 = xxhRound(v1, readU64Le(buf, i));
      v2 = xxhRound(v2, readU64Le(buf, i + 8));
      v3 = xxhRound(v3, readU64Le(buf, i + 16));
      v4 = xxhRound(v4, readU64Le(buf, i + 24));
      i += 32;
    }
    h = (xxhRotl64(v1, 1) + xxhRotl64(v2, 7) +
         xxhRotl64(v3, 12) + xxhRotl64(v4, 18)) & M64;
    h = xxhMerge(h, v1);
    h = xxhMerge(h, v2);
    h = xxhMerge(h, v3);
    h = xxhMerge(h, v4);
  } else {
    h = (seed + XXH_P5) & M64;
  }
  h = (h + BigInt(n)) & M64;
  while (i + 8 <= n) {
    const k1 = xxhRound(0n, readU64Le(buf, i));
    h = xxhRotl64(h ^ k1, 27);
    h = ((h * XXH_P1) + XXH_P4) & M64;
    i += 8;
  }
  if (i + 4 <= n) {
    let k = 0n;
    for (let j = 3; j >= 0; j--) k = (k << 8n) | BigInt(buf[i + j]);
    h = (h ^ ((k * XXH_P1) & M64)) & M64;
    h = xxhRotl64(h, 23);
    h = ((h * XXH_P2) + XXH_P3) & M64;
    i += 4;
  }
  while (i < n) {
    h = (h ^ ((BigInt(buf[i]) * XXH_P5) & M64)) & M64;
    h = (xxhRotl64(h, 11) * XXH_P1) & M64;
    i += 1;
  }
  h ^= h >> 33n;
  h = (h * XXH_P2) & M64;
  h ^= h >> 29n;
  h = (h * XXH_P3) & M64;
  h ^= h >> 32n;
  return h;
}

function benchXxhash642mb() {
  const n = 2097152; // 2 MiB
  const data = byteStream(SEED_XXH, n);
  const h = xxh64(data, 0n);
  return `xxhash64=${hex16(h)} over ${n} bytes`;
}

// ── lz4 block codec (port of stdlib/lz4.ltl — same framing exactly) ──────

const LZ4_MINMATCH = 4;
const LZ4_HASH_BITS = 12;
const LZ4_HASH_SIZE = 1 << LZ4_HASH_BITS;
const LZ4_HASH_MASK = LZ4_HASH_SIZE - 1;
const LZ4_MF_LIMIT = 12;
const LZ4_LAST_LITS = 5;
const LZ4_MAXD = 65535;

function lz4Hash4(buf, i) {
  const v = buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24);
  // Bits 20..31 of the product only depend on the low 32 bits of it, so
  // Math.imul (exact low-32 multiply) is sufficient here.
  return (Math.imul(v, 2654435761) >>> (32 - LZ4_HASH_BITS)) & LZ4_HASH_MASK;
}

function lz4Compress(src) {
  const n = src.length;
  const out = [];
  let anchor = 0;
  let i = 0;
  if (n < LZ4_MF_LIMIT + LZ4_LAST_LITS) {
    const litLen = n;
    if (litLen >= 15) {
      out.push(0xF0);
      let v = litLen - 15;
      while (v >= 255) { out.push(255); v -= 255; }
      out.push(v);
    } else {
      out.push((litLen << 4) & 0xFF);
    }
    for (let k = 0; k < n; k++) out.push(src[k]);
    return out;
  }
  const htab = new Int32Array(LZ4_HASH_SIZE).fill(-1);
  const endLimit = n - LZ4_MF_LIMIT - LZ4_LAST_LITS;
  while (i <= endLimit) {
    const hv = lz4Hash4(src, i);
    const refPos = htab[hv];
    htab[hv] = i;
    if (refPos >= 0 && i - refPos <= LZ4_MAXD &&
        src[refPos] === src[i] && src[refPos + 1] === src[i + 1] &&
        src[refPos + 2] === src[i + 2] && src[refPos + 3] === src[i + 3]) {
      let mlen = 4;
      while (i + mlen < n - LZ4_LAST_LITS &&
             src[refPos + mlen] === src[i + mlen]) mlen++;
      const litLen = i - anchor;
      const mlenT = mlen - LZ4_MINMATCH;
      const tLit = litLen > 15 ? 15 : litLen;
      const tM = mlenT > 15 ? 15 : mlenT;
      out.push(((tLit << 4) | tM) & 0xFF);
      if (litLen >= 15) {
        let v = litLen - 15;
        while (v >= 255) { out.push(255); v -= 255; }
        out.push(v);
      }
      for (let k = 0; k < litLen; k++) out.push(src[anchor + k]);
      const off = i - refPos;
      out.push(off & 0xFF, (off >> 8) & 0xFF);
      if (mlenT >= 15) {
        let v = mlenT - 15;
        while (v >= 255) { out.push(255); v -= 255; }
        out.push(v);
      }
      i += mlen;
      anchor = i;
    } else {
      i++;
    }
  }
  const litLen = n - anchor;
  if (litLen >= 15) {
    out.push(0xF0);
    let v = litLen - 15;
    while (v >= 255) { out.push(255); v -= 255; }
    out.push(v);
  } else {
    out.push((litLen << 4) & 0xFF);
  }
  for (let k = 0; k < litLen; k++) out.push(src[anchor + k]);
  return out;
}

function lz4Decompress(src) {
  const n = src.length;
  const out = [];
  let i = 0;
  while (i < n) {
    const tok = src[i];
    i++;
    let litLen = (tok >> 4) & 0x0F;
    if (litLen === 15) {
      for (;;) {
        const b = src[i]; i++;
        litLen += b;
        if (b !== 255) break;
      }
    }
    for (let k = 0; k < litLen; k++) out.push(src[i + k]);
    i += litLen;
    if (i >= n) break;
    const off = src[i] | (src[i + 1] << 8);
    i += 2;
    let mlen = tok & 0x0F;
    if (mlen === 15) {
      for (;;) {
        const b = src[i]; i++;
        mlen += b;
        if (b !== 255) break;
      }
    }
    mlen += LZ4_MINMATCH;
    const start = out.length - off;
    for (let m = 0; m < mlen; m++) out.push(out[start + m]);
  }
  return out;
}

function benchLz4Roundtrip4mb() {
  const n = 4194304; // 4 MiB
  const src = byteStream(SEED_LZ4, n);
  const comp = lz4Compress(src);
  const dec = lz4Decompress(comp);
  let rt = 1;
  if (dec.length !== n) rt = 0;
  else for (let i = 0; i < n; i++) if (dec[i] !== src[i]) { rt = 0; break; }
  const compArr = Uint8Array.from(comp);
  return `lz4 rt=${rt} len=${n} comp=${comp.length} cdigest=${hex16(fnv64(compArr))}`;
}

// ── ChaCha20 (RFC 8439; mirrors stdlib/chacha20.ltl block()/xor()) ───────

function ccRotl32(v, r) {
  return ((v << r) | (v >>> (32 - r))) >>> 0;
}

function benchChacha201mb() {
  const n = 1048576; // 1 MiB
  const kn = byteStream(SEED_CC, 44);
  const kw = [];
  for (let i = 0; i < 8; i++)
    kw.push((kn[4 * i] | (kn[4 * i + 1] << 8) | (kn[4 * i + 2] << 16) |
             (kn[4 * i + 3] << 24)) >>> 0);
  const nw = [];
  for (let i = 0; i < 3; i++)
    nw.push((kn[32 + 4 * i] | (kn[33 + 4 * i] << 8) | (kn[34 + 4 * i] << 16) |
             (kn[35 + 4 * i] << 24)) >>> 0);
  const pt = byteStream(SEED_CC, n);

  const s = new Uint32Array(16);
  const w = new Uint32Array(16);
  const CONSTANTS = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574];
  const ct = new Uint8Array(n);
  let counter = 1; // initial counter = 1 (RFC 8439 convention)
  for (let i = 0; i < n; i += 64) {
    for (let k = 0; k < 4; k++) s[k] = CONSTANTS[k];
    for (let k = 0; k < 8; k++) s[4 + k] = kw[k];
    s[12] = counter >>> 0;
    s[13] = nw[0]; s[14] = nw[1]; s[15] = nw[2];
    w.set(s);
    const qr = (a, b, c, d) => {
      w[a] = (w[a] + w[b]) >>> 0; w[d] = ccRotl32(w[d] ^ w[a], 16);
      w[c] = (w[c] + w[d]) >>> 0; w[b] = ccRotl32(w[b] ^ w[c], 12);
      w[a] = (w[a] + w[b]) >>> 0; w[d] = ccRotl32(w[d] ^ w[a], 8);
      w[c] = (w[c] + w[d]) >>> 0; w[b] = ccRotl32(w[b] ^ w[c], 7);
    };
    for (let r = 0; r < 10; r++) {
      qr(0, 4, 8, 12); qr(1, 5, 9, 13); qr(2, 6, 10, 14); qr(3, 7, 11, 15);
      qr(0, 5, 10, 15); qr(1, 6, 11, 12); qr(2, 7, 8, 13); qr(3, 4, 9, 14);
    }
    const take = Math.min(64, n - i);
    for (let j = 0; j < take; j++) {
      const word = j >>> 2;
      const blkWord = (w[word] + s[word]) >>> 0;
      const kb = (blkWord >>> ((j & 3) * 8)) & 0xFF;
      ct[i + j] = pt[i + j] ^ kb;
    }
    counter++;
  }
  let ct8 = "";
  for (let i = 0; i < 8; i++) ct8 += ct[i].toString(16).padStart(2, "0");
  return `chacha20 len=${n} ct8=${ct8} digest=${hex16(fnv64(ct))}`;
}

// ── Aho-Corasick (mirrors stdlib/aho_corasick.ltl build()/find_all()) ────

const AHO_TEXT_N = 1048576; // 1 MiB
const AHO_PATS = 1000;
const AHO_ALPHA = 4; // 'a'..'d' (bytes 97..100)

function ahoPattern(pi) {
  const plen = 8 + (pi % 9);
  let st = (SEED_AHO_P ^ BigInt(pi + 1) * KMIX_AHO) & M64;
  const out = [];
  for (let j = 0; j < plen; j++) {
    st = xsStep(st);
    out.push(97 + Number(st & 3n));
  }
  return out;
}

function ahoText(n) {
  let st = SEED_AHO_T;
  const out = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    st = xsStep(st);
    out[i] = 97 + Number(st & 3n);
  }
  return out;
}

function benchAhoCorasick1mb() {
  const patterns = [];
  for (let pi = 0; pi < AHO_PATS; pi++) patterns.push(ahoPattern(pi));
  const text = ahoText(AHO_TEXT_N);

  // trie: goto as Map per node (stdlib uses dicts), fail/output parallel lists
  const goto = [new Map()];
  const fail = [0];
  const output = [[]];
  for (let pi = 0; pi < patterns.length; pi++) {
    const p = patterns[pi];
    let node = 0;
    for (let j = 0; j < p.length; j++) {
      const c = p[j];
      const children = goto[node];
      if (children.has(c)) {
        node = children.get(c);
      } else {
        goto.push(new Map());
        fail.push(0);
        output.push([]);
        const newId = goto.length - 1;
        children.set(c, newId);
        node = newId;
      }
    }
    output[node] = output[node].concat([pi]);
  }

  // BFS fail pointers + output merging (stdlib semantics)
  const queue = [];
  for (const [, child] of goto[0]) {
    fail[child] = 0;
    queue.push(child);
  }
  let qi = 0;
  while (qi < queue.length) {
    const u = queue[qi];
    qi++;
    for (const [c, v] of goto[u]) {
      queue.push(v);
      let f = fail[u];
      while (f > 0 && !goto[f].has(c)) f = fail[f];
      let fallback = 0;
      if (goto[f].has(c) && goto[f].get(c) !== v) fallback = goto[f].get(c);
      fail[v] = fallback;
      output[v] = output[v].concat(output[fallback]);
    }
  }

  // stream the text (stdlib find_all semantics)
  let hits = 0;
  let firstAt = -1;
  let h = FNV_OFF;
  let node = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    while (node > 0 && !goto[node].has(c)) node = fail[node];
    if (goto[node].has(c)) node = goto[node].get(c);
    const outs = output[node];
    for (let j = 0; j < outs.length; j++) {
      hits++;
      if (firstAt < 0) firstAt = i + 1;
      const pid = outs[j];
      const end = i + 1;
      h = fnvUpd(h, pid & 0xFF);
      h = fnvUpd(h, (pid >> 8) & 0xFF);
      h = fnvUpd(h, end & 0xFF);
      h = fnvUpd(h, (end >> 8) & 0xFF);
      h = fnvUpd(h, (end >> 16) & 0xFF);
      h = fnvUpd(h, (end >> 24) & 0xFF);
    }
  }
  return `aho hits=${hits} first_at=${firstAt} digest=${hex16(h)}`;
}

// ── LSD radix sort on u32 (mirrors stdlib/radix_sort.ltl) ────────────────

const RADIX_N = 100000;

function benchRadixSortU32100k() {
  const keys = new Uint32Array(RADIX_N);
  let st = SEED_RADIX;
  for (let i = 0; i < RADIX_N; i++) {
    st = xsStep(st);
    keys[i] = Number((st >> 32n) & 0xFFFFFFFFn);
  }

  let a = keys;
  let b = new Uint32Array(RADIX_N);
  const cnt = new Int32Array(256);
  const pos = new Int32Array(256);
  for (const shift of [0, 8, 16, 24]) {
    cnt.fill(0);
    for (let i = 0; i < RADIX_N; i++) cnt[(a[i] >>> shift) & 0xFF]++;
    let tot = 0;
    for (let k = 0; k < 256; k++) { pos[k] = tot; tot += cnt[k]; }
    for (let i = 0; i < RADIX_N; i++) {
      const v = a[i];
      const k = (v >>> shift) & 0xFF;
      b[pos[k]] = v;
      pos[k]++;
    }
    const t = a; a = b; b = t;
  }

  let ok = 1;
  for (let i = 1; i < RADIX_N; i++) if (a[i - 1] > a[i]) { ok = 0; break; }
  let h = FNV_OFF;
  for (let i = 0; i < RADIX_N; i++) {
    const v = a[i];
    h = fnvUpd(h, v & 0xFF);
    h = fnvUpd(h, (v >>> 8) & 0xFF);
    h = fnvUpd(h, (v >>> 16) & 0xFF);
    h = fnvUpd(h, (v >>> 24) & 0xFF);
  }
  return `radix ok=${ok} n=${RADIX_N} first=${a[0]} last=${a[RADIX_N - 1]} digest=${hex16(h)}`;
}

// ── old benches (unchanged) ───────────────────────────────────────────────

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
  // stdlib micro-benchmarks (canonical summary lines)
  xxhash64_2mb: benchXxhash642mb,
  lz4_roundtrip_4mb: benchLz4Roundtrip4mb,
  chacha20_1mb: benchChacha201mb,
  aho_corasick_1mb: benchAhoCorasick1mb,
  radix_sort_u32_100k: benchRadixSortU32100k,
};

const STDLIB_BENCHMARKS = [
  "xxhash64_2mb",
  "lz4_roundtrip_4mb",
  "chacha20_1mb",
  "aho_corasick_1mb",
  "radix_sort_u32_100k",
];

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());