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

// ── xxHash64 (matches stdlib/xxhash.ltl) ─────────────────────────────
// Uses BigInt for 64-bit arithmetic to match the Lateralus reference.

const MASK64 = BigInt("0xFFFFFFFFFFFFFFFF");
const PRIME64_1 = BigInt("0x9E3779B185EBCA87");
const PRIME64_2 = BigInt("0xC2B2AE3D27D4EB4F");
const PRIME64_3 = BigInt("0x165667B19E3779F9");
const PRIME64_4 = BigInt("0x85EBCA77C2B2AE63");
const PRIME64_5 = BigInt("0x27D4EB2F165667C5");

function u64(x) { return BigInt(x) & MASK64; }

function rotl64(x, r) {
  x = u64(x);
  r = r % 64;
  if (r === 0n) return x;
  return u64((x << BigInt(r)) | (x >> BigInt(64 - r)));
}

function readU64LE(buf, i) {
  let v = 0n;
  for (let j = 0; j < 8; j++) {
    v = v | (BigInt(buf[i + j]) << BigInt(j * 8));
  }
  return u64(v);
}

function readU32LE(buf, i) {
  return buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24);
}

function round64(acc, inp) {
  acc = u64(acc + u64(inp * PRIME64_2));
  acc = rotl64(acc, 31);
  return u64(acc * PRIME64_1);
}

function mergeRound(acc, val) {
  val = round64(0n, val);
  acc = acc ^ val;
  return u64(u64(acc * PRIME64_1) + PRIME64_4);
}

function xxhash64(data, seed) {
  const n = data.length;
  let h = 0n;
  let i = 0;
  const s = u64(seed);
  if (n >= 32) {
    let v1 = u64(s + PRIME64_1 + PRIME64_2);
    let v2 = u64(s + PRIME64_2);
    let v3 = u64(s + 0n);
    let v4 = u64(s - PRIME64_1);
    while (i + 32 <= n) {
      v1 = round64(v1, readU64LE(data, i));
      v2 = round64(v2, readU64LE(data, i + 8));
      v3 = round64(v3, readU64LE(data, i + 16));
      v4 = round64(v4, readU64LE(data, i + 24));
      i += 32;
    }
    h = u64(rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18));
    h = mergeRound(h, v1);
    h = mergeRound(h, v2);
    h = mergeRound(h, v3);
    h = mergeRound(h, v4);
  } else {
    h = u64(s + PRIME64_5);
  }
  h = u64(h + BigInt(n));
  while (i + 8 <= n) {
    const k1 = round64(0n, readU64LE(data, i));
    h = rotl64(h ^ k1, 27);
    h = u64(u64(h * PRIME64_1) + PRIME64_4);
    i += 8;
  }
  if (i + 4 <= n) {
    h = u64(h ^ u64(BigInt(readU32LE(data, i)) * PRIME64_1));
    h = rotl64(h, 23);
    h = u64(u64(h * PRIME64_2) + PRIME64_3);
    i += 4;
  }
  while (i < n) {
    h = u64(h ^ u64(BigInt(data[i]) * PRIME64_5));
    h = u64(rotl64(h, 11) * PRIME64_1);
    i += 1;
  }
  h = h ^ (h >> 33n);
  h = u64(h * PRIME64_2);
  h = h ^ (h >> 29n);
  h = u64(h * PRIME64_3);
  h = h ^ (h >> 32n);
  return h;
}

function lcgNext(state) {
  return (BigInt(state) * 1103515245n + 12345n) % 2147483648n;
}

function generateData(size, seed) {
  const data = new Uint8Array(size);
  let state = BigInt(seed);
  for (let i = 0; i < size; i++) {
    state = lcgNext(state);
    data[i] = Number(state % 256n);
  }
  return data;
}

function benchXxhash64() {
  const data = generateData(2000000, 42);
  return xxhash64(data, 0xC0FFEE).toString();
}

// ── LZ4 compress/decompress (matches stdlib/lz4.ltl block format) ─────

const LZ4_MINMATCH = 4;

function emitVarLen(out, v) {
  while (v >= 255) {
    out.push(255);
    v -= 255;
  }
  out.push(v);
}

function lz4Compress(data) {
  const n = data.length;
  const out = [];
  if (n < LZ4_MINMATCH + 15) {
    out.push(0xF0 | n);
    emitVarLen(out, n - LZ4_MINMATCH);
    for (let i = 0; i < n; i++) out.push(data[i]);
    return out;
  }

  const htab = new Array(65536).fill(-1);
  let anchor = 0;
  let i = 0;
  const endLimit = n - LZ4_MINMATCH;

  while (i <= endLimit) {
    const h = ((data[i] << 24) | (data[i + 1] << 16) | (data[i + 2] << 8) | data[i + 3]) & 0xFFFF;
    const ref = htab[h];
    htab[h] = i;

    if (ref >= 0 &&
        data[ref] === data[i] &&
        data[ref + 1] === data[i + 1] &&
        data[ref + 2] === data[i + 2] &&
        data[ref + 3] === data[i + 3]) {
      let matchLen = LZ4_MINMATCH;
      while (i + matchLen < n && ref + matchLen < n &&
             data[ref + matchLen] === data[i + matchLen]) {
        matchLen++;
      }

      const litLen = i - anchor;
      const fl = (Math.min(litLen, 15) << 4);
      const ml = Math.min(matchLen, 15);
      out.push(fl | ml);
      emitVarLen(out, litLen >= 15 ? litLen - 15 : 0);
      for (let k = anchor; k < i; k++) out.push(data[k]);
      emitVarLen(out, matchLen >= 15 ? matchLen - 15 : 0);
      const off = i - ref;
      out.push(off & 0xFF);
      out.push((off >> 8) & 0xFF);

      i += matchLen;
      anchor = i;
      const start = Math.max(0, anchor - matchLen);
      for (let k = start; k < anchor - 1; k++) {
        const hk = ((data[k] << 24) | (data[k + 1] << 16) | (data[k + 2] << 8) | data[k + 3]) & 0xFFFF;
        htab[hk] = k;
      }
    } else {
      i++;
    }
  }

  const litLen = n - anchor;
  const fl = Math.min(litLen, 15) << 4;
  out.push(fl);
  emitVarLen(out, litLen >= 15 ? litLen - 15 : 0);
  for (let k = anchor; k < n; k++) out.push(data[k]);
  out.push(0);
  return out;
}

function lz4Decompress(data) {
  const out = [];
  let i = 0;
  const n = data.length;
  while (i < n) {
    const tok = data[i];
    i += 1;
    let litLen = tok >> 4;
    if (litLen === 15) {
      while (i < n && data[i] === 255) {
        litLen += 255;
        i += 1;
      }
      if (i < n) { litLen += data[i]; i += 1; }
    }
    if (litLen > 0) {
      for (let k = 0; k < litLen; k++) out.push(data[i + k]);
      i += litLen;
    }
    if (i >= n) break;
    let ml = tok & 0x0F;
    if (ml === 15) {
      while (i < n && data[i] === 255) {
        ml += 255;
        i += 1;
      }
      if (i < n) { ml += data[i]; i += 1; }
    }
    ml += LZ4_MINMATCH;
    if (i + 2 > n) break;
    const off = data[i] | (data[i + 1] << 8);
    i += 2;
    const start = out.length - off;
    for (let k = 0; k < ml; k++) out.push(out[start + k]);
  }
  return out;
}

function randData(size, seed) {
  const data = new Uint8Array(size);
  let state = BigInt(seed);
  for (let i = 0; i < size; i++) {
    state = lcgNext(state);
    data[i] = Number(state % 256n);
  }
  return data;
}

function benchLz4() {
  const data = randData(4000000, 42);
  const comp = lz4Compress(data);
  const dec = lz4Decompress(comp);
  const ok = dec.length === data.length &&
    dec.every((v, idx) => v === data[idx]);
  return comp.length + "," + ok;
}

// ── ChaCha20 (RFC 8439) ───────────────────────────────────────────────

function rotl32(v, c) { return ((v << c) | (v >>> (32 - c))) >>> 0; }

function quarterRound(a, b, c, d) {
  a = (a + b) >>> 0;
  d = rotl32(d ^ a, 16);
  c = (c + d) >>> 0;
  b = rotl32(b ^ c, 12);
  a = (a + b) >>> 0;
  d = rotl32(d ^ a, 8);
  c = (c + d) >>> 0;
  b = rotl32(b ^ c, 7);
  return [a, b, c, d];
}

function chacha20Block(key, counter, nonce) {
  const constStr = "expand 32-byte k";
  const constBytes = [];
  for (let i = 0; i < 16; i++) constBytes.push(constStr.charCodeAt(i));
  const state = [];
  for (let g = 0; g < 4; g++) {
    state.push((constBytes[g * 4] |
                (constBytes[g * 4 + 1] << 8) |
                (constBytes[g * 4 + 2] << 16) |
                (constBytes[g * 4 + 3] << 24)) >>> 0);
  }
  for (let g = 0; g < 8; g++) {
    state.push((key[g * 4] |
                (key[g * 4 + 1] << 8) |
                (key[g * 4 + 2] << 16) |
                (key[g * 4 + 3] << 24)) >>> 0);
  }
  state.push(counter >>> 0);
  for (let g = 0; g < 3; g++) {
    state.push((nonce[g * 4] |
                (nonce[g * 4 + 1] << 8) |
                (nonce[g * 4 + 2] << 16) |
                (nonce[g * 4 + 3] << 24)) >>> 0);
  }
  const work = state.slice();
  for (let r = 0; r < 10; r++) {
    [work[0], work[1], work[2], work[3]] = quarterRound(work[0], work[1], work[2], work[3]);
    [work[5], work[6], work[7], work[4]] = quarterRound(work[5], work[6], work[7], work[4]);
    [work[10], work[11], work[8], work[9]] = quarterRound(work[10], work[11], work[8], work[9]);
    [work[15], work[12], work[13], work[14]] = quarterRound(work[15], work[12], work[13], work[14]);
    [work[0], work[5], work[10], work[15]] = quarterRound(work[0], work[5], work[10], work[15]);
    [work[1], work[6], work[11], work[12]] = quarterRound(work[1], work[6], work[11], work[12]);
    [work[2], work[7], work[8], work[13]] = quarterRound(work[2], work[7], work[8], work[13]);
    [work[3], work[9], work[14], work[4]] = quarterRound(work[3], work[9], work[14], work[4]);
  }
  const out = [];
  for (let i = 0; i < 16; i++) {
    const v = (state[i] + work[i]) >>> 0;
    out.push(v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF, (v >>> 24) & 0xFF);
  }
  return out;
}

function chacha20Xor(key, nonce, counter, data) {
  const ks = [];
  const blocksNeeded = Math.ceil(data.length / 64);
  for (let b = 0; b < blocksNeeded; b++) {
    const block = chacha20Block(key, counter + b, nonce);
    for (let i = 0; i < 64; i++) ks.push(block[i]);
  }
  const result = [];
  for (let i = 0; i < data.length; i++) result.push(data[i] ^ ks[i]);
  return result;
}

function benchChaCha20() {
  const data = randData(1000000, 42);
  const key = new Uint8Array(32);
  const nonce = new Uint8Array(12);
  const ct = chacha20Xor(key, nonce, 1, data);
  const pt = chacha20Xor(key, nonce, 1, ct);
  let ok = true;
  for (let i = 0; i < data.length; i++) {
    if (pt[i] !== data[i]) { ok = false; break; }
  }
  return ok;
}

// ── Aho-Corasick ──────────────────────────────────────────────────────

function ahoCorasickBuild(patterns) {
  const nodes = [{ next: {}, fail: 0, out: false }];
  for (const pat of patterns) {
    let node = 0;
    for (const ch of pat) {
      if (!(ch in nodes[node].next)) {
        nodes[node].next[ch] = nodes.length;
        nodes.push({ next: {}, fail: 0, out: false });
      }
      node = nodes[node].next[ch];
    }
    nodes[node].out = true;
  }
  const q = [];
  for (const ch of Object.keys(nodes[0].next)) q.push(nodes[0].next[ch]);
  while (q.length) {
    const r = q.shift();
    for (const [ch, u] of Object.entries(nodes[r].next)) {
      q.push(u);
      let f = nodes[r].fail;
      while (f && !(ch in nodes[f].next)) f = nodes[f].fail;
      nodes[u].fail = f ? nodes[f].next[ch] : 0;
      nodes[u].out = nodes[u].out || nodes[nodes[u].fail].out;
    }
  }
  return nodes;
}

function ahoCorasickFindAll(nodes, text) {
  let hits = 0;
  let state = 0;
  for (const ch of text) {
    while (state && !(ch in nodes[state].next)) state = nodes[state].fail;
    state = nodes[state].next[ch] || 0;
    if (nodes[state].out) hits++;
  }
  return hits;
}

function randText(size, seed) {
  let state = BigInt(seed);
  const chars = [];
  for (let i = 0; i < size; i++) {
    state = lcgNext(state);
    chars.push(String.fromCharCode(97 + Number(state % 256n) % 26));
  }
  return chars.join("");
}

function randPatterns(count, length, seed) {
  let state = BigInt(seed);
  const pats = [];
  for (let p = 0; p < count; p++) {
    const pat = [];
    for (let k = 0; k < length; k++) {
      state = lcgNext(state);
      pat.push(String.fromCharCode(97 + Number(state % 256n) % 26));
    }
    pats.push(pat.join(""));
  }
  return pats;
}

function benchAhoCorasick() {
  const text = randText(1000000, 42);
  const patterns = randPatterns(1000, 8, 12345);
  const nodes = ahoCorasickBuild(patterns);
  return ahoCorasickFindAll(nodes, text);
}

// ── Radix sort u32 (LSD, base-256) ────────────────────────────────────

function radixSortU32(arr) {
  const result = arr.slice();
  const n = result.length;
  if (n <= 1) return result;
  for (let pass = 0; pass < 4; pass++) {
    const counts = new Array(256).fill(0);
    for (let i = 0; i < n; i++) {
      const byte = (result[i] >>> (pass * 8)) & 0xFF;
      counts[byte]++;
    }
    let total = 0;
    for (let b = 0; b < 256; b++) {
      const c = counts[b];
      counts[b] = total;
      total += c;
    }
    const output = new Array(n);
    for (let i = 0; i < n; i++) {
      const v = result[i];
      const byte = (v >>> (pass * 8)) & 0xFF;
      const pos = counts[byte];
      output[pos] = v;
      counts[byte] = pos + 1;
    }
    result.splice(0, n, ...output);
  }
  return result;
}

function randKeys(count, seed) {
  const keys = new Array(count);
  let state = BigInt(seed);
  for (let i = 0; i < count; i++) {
    state = lcgNext(state);
    keys[i] = Number(state % 4294967296n);
  }
  return keys;
}

function benchRadixSortU32() {
  const keys = randKeys(100000, 42);
  const sorted = radixSortU32(keys);
  let ok = true;
  for (let i = 0; i < sorted.length - 1; i++) {
    if (sorted[i] > sorted[i + 1]) { ok = false; break; }
  }
  return ok + "," + sorted[0] + "," + sorted[sorted.length - 1];
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  bench_xxhash64: benchXxhash64,
  bench_lz4: benchLz4,
  bench_chacha20: benchChaCha20,
  bench_aho_corasick: benchAhoCorasick,
  bench_radix_sort_u32: benchRadixSortU32,
};

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
