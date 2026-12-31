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

// --- stdlib micro-benchmarks (benchmark-ingest bounty) -------------------
// Same inputs / expected outputs as bench.py and the Lateralus programs.
const MIB = 1024 * 1024;
const PATTERN = "the quick brown fox jumps over the lazy dog 0123456789; ";
function dataBytes(n) {
  const pat = Buffer.from(PATTERN, "ascii");
  const out = Buffer.alloc(n);
  for (let i = 0; i < n; i++) out[i] = pat[i % pat.length];
  return out;
}
function checksum(bs) { let s = 0; for (const b of bs) s += b; return s; }

function xxhash64Bench() {
  const buf = dataBytes(2 * MIB);
  const M = (1n << 64n) - 1n;
  const P1 = 0x9E3779B185EBCA87n, P2 = 0xC2B2AE3D27D4EB4Fn,
        P3 = 0x165667B19E3779F9n, P4 = 0x85EBCA77C2B2AE63n,
        P5 = 0x27D4EB2F165667C5n;
  const rotl = (v, r) => ((v << BigInt(r)) | (v >> BigInt(64 - r))) & M;
  const rnd = (acc, inp) => (rotl((acc + inp * P2) & M, 31) * P1) & M;
  const merge = (acc, val) => ((acc ^ rnd(0n, val)) * P1 + P4) & M;
  const u64 = (i) => buf.readBigUInt64LE(i);
  const n = buf.length;
  let i = 0, h;
  if (n >= 32) {
    let v1 = (P1 + P2) & M, v2 = P2, v3 = 0n, v4 = (-P1) & M;
    while (i + 32 <= n) {
      v1 = rnd(v1, u64(i)); v2 = rnd(v2, u64(i + 8));
      v3 = rnd(v3, u64(i + 16)); v4 = rnd(v4, u64(i + 24));
      i += 32;
    }
    h = (rotl(v1, 1) + rotl(v2, 7) + rotl(v3, 12) + rotl(v4, 18)) & M;
    h = merge(merge(merge(merge(h, v1), v2), v3), v4);
  } else h = P5;
  h = (h + BigInt(n)) & M;
  while (i + 8 <= n) { h = (rotl(h ^ rnd(0n, u64(i)), 27) * P1 + P4) & M; i += 8; }
  if (i + 4 <= n) {
    h = (rotl(h ^ ((BigInt(buf.readUInt32LE(i)) * P1) & M), 23) * P2 + P3) & M;
    i += 4;
  }
  while (i < n) { h = (rotl(h ^ ((BigInt(buf[i]) * P5) & M), 11) * P1) & M; i++; }
  h ^= h >> 33n; h = (h * P2) & M;
  h ^= h >> 29n; h = (h * P3) & M;
  h ^= h >> 32n;
  return h.toString();
}

function lz4Compress(src) {
  const n = src.length, out = [];
  let anchor = 0, i = 0;
  const emitVar = (v) => { while (v >= 255) { out.push(255); v -= 255; } out.push(v); };
  const literalRun = (lit) => {
    if (lit.length >= 15) { out.push(0xF0); emitVar(lit.length - 15); }
    else out.push(lit.length << 4);
    for (const b of lit) out.push(b);
  };
  if (n < 17) { literalRun(src); return Buffer.from(out); }
  const htab = new Array(4096).fill(-1);
  const endLimit = n - 17;
  while (i <= endLimit) {
    const v = src.readUInt32LE(i);
    const hv = (Math.imul(v, 2654435761) >>> 20) & 4095;
    const ref = htab[hv];
    htab[hv] = i;
    if (ref >= 0 && i - ref <= 65535 &&
        src[ref] === src[i] && src[ref + 1] === src[i + 1] &&
        src[ref + 2] === src[i + 2] && src[ref + 3] === src[i + 3]) {
      let mlen = 4;
      while (i + mlen < n - 5 && src[ref + mlen] === src[i + mlen]) mlen++;
      const lit = src.subarray(anchor, i), mlenT = mlen - 4;
      out.push((Math.min(lit.length, 15) << 4) | Math.min(mlenT, 15));
      if (lit.length >= 15) emitVar(lit.length - 15);
      for (const b of lit) out.push(b);
      const off = i - ref;
      out.push(off & 0xFF, off >> 8);
      if (mlenT >= 15) emitVar(mlenT - 15);
      i += mlen; anchor = i;
    } else i++;
  }
  literalRun(src.subarray(anchor));
  return Buffer.from(out);
}
function lz4Decompress(src) {
  const out = [];
  let i = 0;
  while (i < src.length) {
    const tok = src[i++];
    let litLen = tok >> 4;
    if (litLen === 15) { let b; do { b = src[i++]; litLen += b; } while (b === 255); }
    for (let k = 0; k < litLen; k++) out.push(src[i + k]);
    i += litLen;
    if (i >= src.length) break;
    const off = src[i] | (src[i + 1] << 8); i += 2;
    let mlen = tok & 0x0F;
    if (mlen === 15) { let b; do { b = src[i++]; mlen += b; } while (b === 255); }
    mlen += 4;
    const start = out.length - off;
    for (let m = 0; m < mlen; m++) out.push(out[start + m]);
  }
  return Buffer.from(out);
}
function lz4Bench() {
  const src = dataBytes(4 * MIB);
  const packed = lz4Compress(src);
  const back = lz4Decompress(packed);
  return `${packed.length}:${back.equals(src) ? 1 : 0}:${checksum(back)}`;
}

function chacha20Bench() {
  const key = Buffer.from("0123456789abcdef0123456789abcdef", "ascii");
  const nonce = Buffer.from("12345678abcd", "ascii");
  const data = dataBytes(MIB);
  const rotl = (v, r) => ((v << r) | (v >>> (32 - r))) >>> 0;
  function qr(s, a, b, c, d) {
    s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl(s[d] ^ s[a], 16);
    s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl(s[b] ^ s[c], 12);
    s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl(s[d] ^ s[a], 8);
    s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl(s[b] ^ s[c], 7);
  }
  const out = Buffer.alloc(data.length);
  let counter = 1;
  for (let off = 0; off < data.length; off += 64) {
    const state = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574];
    for (let j = 0; j < 32; j += 4) state.push(key.readUInt32LE(j));
    state.push(counter);
    for (let j = 0; j < 12; j += 4) state.push(nonce.readUInt32LE(j));
    const w = state.slice();
    for (let r = 0; r < 10; r++) {
      qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15);
      qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14);
    }
    const ks = Buffer.alloc(64);
    for (let j = 0; j < 16; j++) ks.writeUInt32LE((w[j] + state[j]) >>> 0, j * 4);
    const take = Math.min(64, data.length - off);
    for (let j = 0; j < take; j++) out[off + j] = data[off + j] ^ ks[j];
    counter++;
  }
  return `${checksum(out)}:${out[0]}:${out[out.length - 1]}`;
}

function ahoCorasickBench() {
  const patterns = Array.from({ length: 1000 },
    (_, i) => "pat" + String(i).padStart(4, "0"));
  const unit = "alpha beta gamma pat0042 delta pat0999 epsilon zeta; ";
  const text = unit.repeat(Math.floor(MIB / 54) + 1).slice(0, MIB);
  const goto_ = [new Map()], fail = [0], output = [[]];
  patterns.forEach((p, pi) => {
    let node = 0;
    for (const ch of p) {
      const c = ch.charCodeAt(0);
      if (!goto_[node].has(c)) {
        goto_[node].set(c, goto_.length);
        goto_.push(new Map()); fail.push(0); output.push([]);
      }
      node = goto_[node].get(c);
    }
    output[node].push(pi);
  });
  const queue = [];
  for (const child of goto_[0].values()) { fail[child] = 0; queue.push(child); }
  while (queue.length) {
    const u = queue.shift();
    for (const [c, v] of goto_[u]) {
      queue.push(v);
      let f = fail[u];
      while (f > 0 && !goto_[f].has(c)) f = fail[f];
      const fallback = goto_[f].has(c) && goto_[f].get(c) !== v ? goto_[f].get(c) : 0;
      fail[v] = fallback;
      output[v] = output[v].concat(output[fallback]);
    }
  }
  let node = 0, hits = 0, pidSum = 0, endSum = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    while (node > 0 && !goto_[node].has(c)) node = fail[node];
    if (goto_[node].has(c)) node = goto_[node].get(c);
    for (const pid of output[node]) { hits++; pidSum += pid; endSum += i + 1; }
  }
  return `${hits}:${pidSum}:${endSum}`;
}

function radixSortBench() {
  let xs = [], x = 0x12345678;
  for (let i = 0; i < 100000; i++) {
    x ^= (x << 13); x ^= x >>> 17; x ^= (x << 5); x >>>= 0;
    xs.push(x);
  }
  for (const shift of [0, 8, 16, 24]) {
    const buckets = Array.from({ length: 256 }, () => []);
    for (const v of xs) buckets[(v >>> shift) & 0xFF].push(v);
    xs = buckets.flat();
  }
  let weighted = 0;
  xs.forEach((v, i) => { weighted = (weighted + (i + 1) * v) % 1000000007; });
  return `${xs[0]}:${xs[50000]}:${xs[xs.length - 1]}:${weighted}`;
}


const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  xxhash64: xxhash64Bench,
  lz4: lz4Bench,
  chacha20: chacha20Bench,
  aho_corasick: ahoCorasickBench,
  radix_sort: radixSortBench,
};

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
