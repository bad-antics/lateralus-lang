// Node.js reference implementations for the stdlib micro-benchmarks.
// Mirrors benchmarks/src/stdlib_suite.ltl exactly: same deterministic
// inputs, same algorithms, same one-line outputs.
// Usage: node stdlib_bench.js <bench> [size]
"use strict";

const MASK64 = (1n << 64n) - 1n;
const CHUNK = 4096;
const BOUNTY_SIZES = {
  xxhash: 2 * 1024 * 1024,
  lz4: 4 * 1024 * 1024,
  chacha20: 1 * 1024 * 1024,
  aho_corasick: 1 * 1024 * 1024,
  radix_sort: 100000,
};

function chunkBytes(seed, n = CHUNK) {
  let state = seed & 0x7fffffff;
  const out = Buffer.alloc(n);
  for (let i = 0; i < n; i++) {
    state = (Math.imul(state, 1103515245) + 12345) & 0x7fffffff;
    out[i] = (state >> 16) & 0xff;
  }
  return out;
}

function makeBytes(n, seed) {
  const chunk = chunkBytes(seed);
  const reps = Math.ceil(n / chunk.length);
  return Buffer.concat(Array(reps).fill(chunk)).subarray(0, n);
}

function makeText(n) {
  const chunk = "the quick brown fox pat0042 jumps over the lazy dog " +
    "pat0777 while lateralus hashes codecs and crypto pat0001 ";
  return chunk.repeat(Math.ceil(n / chunk.length)).slice(0, n);
}

function makeKeys(n) {
  let state = 22222;
  const chunk = [];
  for (let i = 0; i < 1000; i++) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    chunk.push(state);
  }
  const out = [];
  while (out.length < n) out.push(...chunk);
  return out.slice(0, n);
}

// -- xxHash64 (BigInt) -------------------------------------------------------
const P1 = 0x9e3779b185ebca87n, P2 = 0xc2b2ae3d27d4eb4fn,
      P3 = 0x165667b19e3779f9n, P4 = 0x85ebca77c2b2ae63n,
      P5 = 0x27d4eb2f165667c5n;
const rotl = (v, r) => ((v << BigInt(r)) | (v >> BigInt(64 - r))) & MASK64;
const round64 = (acc, inp) => (rotl((acc + inp * P2) & MASK64, 31) * P1) & MASK64;
const merge = (acc, val) => ((acc ^ round64(0n, val)) * P1 + P4) & MASK64;

function xxhash64(buf, seed = 0n) {
  const n = buf.length;
  let i = 0, h;
  const u64le = (j) => buf.readBigUInt64LE(j);
  const u32le = (j) => BigInt(buf.readUInt32LE(j));
  if (n >= 32) {
    let v1 = (seed + P1 + P2) & MASK64, v2 = (seed + P2) & MASK64,
        v3 = seed & MASK64, v4 = (seed - P1) & MASK64;
    while (i + 32 <= n) {
      v1 = round64(v1, u64le(i)); v2 = round64(v2, u64le(i + 8));
      v3 = round64(v3, u64le(i + 16)); v4 = round64(v4, u64le(i + 24));
      i += 32;
    }
    h = (rotl(v1, 1) + rotl(v2, 7) + rotl(v3, 12) + rotl(v4, 18)) & MASK64;
    h = merge(h, v1); h = merge(h, v2); h = merge(h, v3); h = merge(h, v4);
  } else {
    h = (seed + P5) & MASK64;
  }
  h = (h + BigInt(n)) & MASK64;
  while (i + 8 <= n) {
    h ^= round64(0n, u64le(i));
    h = (rotl(h, 27) * P1 + P4) & MASK64;
    i += 8;
  }
  if (i + 4 <= n) {
    h ^= (u32le(i) * P1) & MASK64;
    h = (rotl(h, 23) * P2 + P3) & MASK64;
    i += 4;
  }
  while (i < n) {
    h ^= (BigInt(buf[i]) * P5) & MASK64;
    h = (rotl(h, 11) * P1) & MASK64;
    i++;
  }
  h ^= h >> 33n; h = (h * P2) & MASK64;
  h ^= h >> 29n; h = (h * P3) & MASK64;
  h ^= h >> 32n;
  return h;
}

// -- LZ4 block codec (mirrors stdlib/lz4.ltl greedy matcher) -----------------
function lz4Compress(src) {
  const n = src.length;
  const out = [];
  const emitVar = (v) => { while (v >= 255) { out.push(255); v -= 255; } out.push(v); };
  const hash4 = (i) => (Math.imul(src.readUInt32LE(i), 2654435761) >>> 20) & 4095;
  if (n < 17) {
    if (n >= 15) { out.push(0xf0); emitVar(n - 15); }
    else out.push((n << 4) & 0xff);
    for (const b of src) out.push(b);
    return Buffer.from(out);
  }
  const htab = new Array(4096).fill(-1);
  let anchor = 0, i = 0;
  const endLimit = n - 17;
  while (i <= endLimit) {
    const hv = hash4(i);
    const ref = htab[hv];
    htab[hv] = i;
    if (ref >= 0 && i - ref <= 65535 &&
        src[ref] === src[i] && src[ref + 1] === src[i + 1] &&
        src[ref + 2] === src[i + 2] && src[ref + 3] === src[i + 3]) {
      let mlen = 4;
      while (i + mlen < n - 5 && src[ref + mlen] === src[i + mlen]) mlen++;
      const litLen = i - anchor, mlenT = mlen - 4;
      out.push(((Math.min(litLen, 15) << 4) | Math.min(mlenT, 15)) & 0xff);
      if (litLen >= 15) emitVar(litLen - 15);
      for (let k = 0; k < litLen; k++) out.push(src[anchor + k]);
      const off = i - ref;
      out.push(off & 0xff, (off >> 8) & 0xff);
      if (mlenT >= 15) emitVar(mlenT - 15);
      i += mlen; anchor = i;
    } else i++;
  }
  const litLen = n - anchor;
  if (litLen >= 15) { out.push(0xf0); emitVar(litLen - 15); }
  else out.push((litLen << 4) & 0xff);
  for (let k = anchor; k < n; k++) out.push(src[k]);
  return Buffer.from(out);
}

function lz4Decompress(src) {
  const out = [];
  let i = 0;
  const n = src.length;
  while (i < n) {
    const tok = src[i++];
    let litLen = tok >> 4;
    if (litLen === 15) {
      let b;
      do { b = src[i++]; litLen += b; } while (b === 255);
    }
    for (let k = 0; k < litLen; k++) out.push(src[i + k]);
    i += litLen;
    if (i >= n) break;
    const off = src[i] | (src[i + 1] << 8); i += 2;
    let mlen = tok & 0x0f;
    if (mlen === 15) {
      let b;
      do { b = src[i++]; mlen += b; } while (b === 255);
    }
    mlen += 4;
    const start = out.length - off;
    for (let m = 0; m < mlen; m++) out.push(out[start + m]);
  }
  return Buffer.from(out);
}

// -- ChaCha20 (RFC 8439) ------------------------------------------------------
const rotl32 = (v, r) => ((v << r) | (v >>> (32 - r))) >>> 0;
function quarter(s, a, b, c, d) {
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 16);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 12);
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 8);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 7);
}
function chacha20Xor(key, nonce, counter, data) {
  const out = Buffer.alloc(data.length);
  let i = 0;
  while (i < data.length) {
    const s = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574];
    for (let j = 0; j < 32; j += 4) s.push(key.readUInt32LE(j));
    s.push(counter >>> 0);
    for (let j = 0; j < 12; j += 4) s.push(nonce.readUInt32LE(j));
    const w = [...s];
    for (let r = 0; r < 10; r++) {
      quarter(w, 0, 4, 8, 12); quarter(w, 1, 5, 9, 13);
      quarter(w, 2, 6, 10, 14); quarter(w, 3, 7, 11, 15);
      quarter(w, 0, 5, 10, 15); quarter(w, 1, 6, 11, 12);
      quarter(w, 2, 7, 8, 13); quarter(w, 3, 4, 9, 14);
    }
    const ks = Buffer.alloc(64);
    for (let k = 0; k < 16; k++) ks.writeUInt32LE((w[k] + s[k]) >>> 0, k * 4);
    const take = Math.min(64, data.length - i);
    for (let j = 0; j < take; j++) out[i + j] = data[i + j] ^ ks[j];
    i += 64; counter++;
  }
  return out;
}

// -- Aho-Corasick -------------------------------------------------------------
function ahoFindAll(patterns, text) {
  const goto = [new Map()], fail = [0], output = [[]];
  patterns.forEach((p, pid) => {
    let node = 0;
    for (const ch of p) {
      if (!goto[node].has(ch)) {
        goto[node].set(ch, goto.length);
        goto.push(new Map()); fail.push(0); output.push([]);
      }
      node = goto[node].get(ch);
    }
    output[node].push(pid);
  });
  const q = [];
  for (const child of goto[0].values()) { fail[child] = 0; q.push(child); }
  while (q.length) {
    const u = q.shift();
    for (const [ch, v] of goto[u]) {
      q.push(v);
      let f = fail[u];
      while (f > 0 && !goto[f].has(ch)) f = fail[f];
      let fallback = goto[f].has(ch) ? goto[f].get(ch) : 0;
      if (fallback === v) fallback = 0;
      fail[v] = fallback;
      output[v] = output[v].concat(output[fallback]);
    }
  }
  const hits = [];
  let node = 0;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    while (node > 0 && !goto[node].has(ch)) node = fail[node];
    node = goto[node].has(ch) ? goto[node].get(ch) : 0;
    for (const pid of output[node]) hits.push([pid, i + 1]);
  }
  return hits;
}

// -- Radix sort u32 -----------------------------------------------------------
function radixSortU32(xs) {
  for (const shift of [0, 8, 16, 24]) {
    const buckets = Array.from({ length: 256 }, () => []);
    for (const v of xs) buckets[(v >>> shift) & 0xff].push(v);
    xs = buckets.flat();
  }
  return xs;
}

function run(bench, size) {
  if (bench === "xxhash") {
    return `xxhash ${xxhash64(makeBytes(size, 11111))}`;
  }
  if (bench === "lz4") {
    const data = makeBytes(size, 33333);
    const comp = lz4Compress(data);
    const decomp = lz4Decompress(comp);
    let sum = 0n;
    for (const b of decomp) sum = (sum + BigInt(b)) & MASK64;
    return `lz4 ${comp.length} ${sum} ${decomp.equals(data) ? 1 : 0}`;
  }
  if (bench === "chacha20") {
    const enc = chacha20Xor(Buffer.from([...Array(32).keys()]),
      Buffer.from([...Array(12).keys()]), 1, makeBytes(size, 44444));
    let sum = 0n;
    for (const b of enc) sum = (sum + BigInt(b)) & MASK64;
    return `chacha20 ${sum} ${enc.subarray(0, 8).toString("hex")}`;
  }
  if (bench === "aho_corasick") {
    const patterns = Array.from({ length: 1000 },
      (_, i) => "pat" + String(i).padStart(4, "0"));
    const hits = ahoFindAll(patterns, makeText(size));
    return `aho_corasick ${hits.length} ` +
      `${hits.reduce((a, h) => a + h[0], 0)} ${hits.reduce((a, h) => a + h[1], 0)}`;
  }
  if (bench === "radix_sort") {
    const srt = radixSortU32(makeKeys(size));
    let checksum = 0n;
    srt.forEach((v, i) => { checksum = (checksum + BigInt(i + 1) * BigInt(v)) & MASK64; });
    return `radix_sort ${checksum} ${srt[0]} ${srt[srt.length - 1]}`;
  }
  throw new Error("unknown bench " + bench);
}

const bench = process.argv[2];
const size = process.argv[3] ? parseInt(process.argv[3], 10) : BOUNTY_SIZES[bench];
console.log(run(bench, size));
