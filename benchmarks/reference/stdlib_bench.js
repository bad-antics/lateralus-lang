#!/usr/bin/env node
"use strict";

function fnv1a64(buf) {
  let h = 0xcbf29ce484222325n;
  const prime = 0x100000001b3n, mask = 0xffffffffffffffffn;
  for (let i = 0; i < buf.length; i++) h = ((h ^ BigInt(buf[i])) * prime) & mask;
  return h;
}

function xxh64(buf, seed = 0n) {
  const P1 = 11400714785074694791n, P2 = 14029467366897019727n, P3 = 1609587929392839161n, P4 = 9650029242287828579n, P5 = 2870177450012600261n;
  const M = 0xffffffffffffffffn;
  const rotl = (x, r) => ((x << r) | (x >> (64n - r))) & M;
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const n = buf.length;
  let i = 0, h = 0n;
  if (n >= 32) {
    let v1 = (seed + P1 + P2) & M, v2 = (seed + P2) & M, v3 = seed & M, v4 = (seed - P1) & M;
    while (i <= n - 32) {
      v1 = (rotl((v1 + dv.getBigUint64(i, true) * P2) & M, 31n) * P1) & M;
      v2 = (rotl((v2 + dv.getBigUint64(i + 8, true) * P2) & M, 31n) * P1) & M;
      v3 = (rotl((v3 + dv.getBigUint64(i + 16, true) * P2) & M, 31n) * P1) & M;
      v4 = (rotl((v4 + dv.getBigUint64(i + 24, true) * P2) & M, 31n) * P1) & M;
      i += 32;
    }
    h = (rotl(v1, 1n) + rotl(v2, 7n) + rotl(v3, 12n) + rotl(v4, 18n)) & M;
    for (let v of [v1, v2, v3, v4]) {
      v = (rotl((v * P2) & M, 31n) * P1) & M;
      h = (((h ^ v) * P1) + P4) & M;
    }
  } else { h = (seed + P5) & M; }
  h = (h + BigInt(n)) & M;
  while (i + 8 <= n) {
    const k1 = (rotl((dv.getBigUint64(i, true) * P2) & M, 31n) * P1) & M;
    h = ((rotl(h ^ k1, 27n) * P1) + P4) & M;
    i += 8;
  }
  while (i + 4 <= n) {
    const k1 = (BigInt(dv.getUint32(i, true)) * P1) & M;
    h = ((rotl(h ^ k1, 23n) * P2) + P3) & M;
    i += 4;
  }
  while (i < n) {
    h = (rotl(h ^ ((BigInt(buf[i]) * P5) & M), 11n) * P1) & M;
    i += 1;
  }
  h ^= h >> 33n; h = (h * P2) & M; h ^= h >> 29n; h = (h * P3) & M; h ^= h >> 32n;
  return h;
}

function benchXxhash64() {
  const n = 2 * 1024 * 1024;
  const buf = new Uint8Array(n);
  let x = 0x12345678 >>> 0;
  for (let i = 0; i < n; i++) {
    x = (Math.imul(x, 1664525) + 1013904223) >>> 0;
    buf[i] = (x >>> 24) & 0xff;
  }
  return xxh64(buf, 0n).toString();
}

function benchLz4() {
  const n = 4 * 1024 * 1024;
  const pat = Buffer.from("lateralus-telemetry-frame-0001::status=OK::latency_us=42\n", "utf8");
  const src = new Uint8Array(n);
  for (let i = 0; i < n; i++) src[i] = pat[i % pat.length];
  const out = [];
  const ht = new Int32Array(4096).fill(-1);
  let anchor = 0, i = 0;
  const mfLimit = n - 12;
  while (i < mfLimit) {
    const v = (src[i] | (src[i+1] << 8) | (src[i+2] << 16) | (src[i+3] << 24)) >>> 0;
    const h = (Math.imul(v, 2654435761) >>> 20) & 4095;
    const ref = ht[h];
    ht[h] = i;
if (ref >= 0 && (i - ref) <= 65535 && src[ref] === src[i] && src[ref+1] === src[i+1] && src[ref+2] === src[i+2] && src[ref+3] === src[i+3]) {
let ml = 4;
while (i + ml < n - 5 && src[ref + ml] === src[i + ml]) ml++;
const litLen = i - anchor;
out.push(((litLen >= 15 ? 15 : litLen) << 4) | ((ml - 4) >= 15 ? 15 : (ml - 4)));
if (litLen >= 15) { let rem = litLen - 15; while (rem >= 255) { out.push(255); rem -= 255; } out.push(rem); }
for (let k = anchor; k < i; k++) out.push(src[k]);
const off = i - ref;
out.push(off & 0xff, (off >>> 8) & 0xff);
if (ml - 4 >= 15) { let rem = ml - 4 - 15; while (rem >= 255) { out.push(255); rem -= 255; } out.push(rem); }
i += ml; anchor = i;
} else { i++; }
}
const litLen = n - anchor;
out.push((litLen >= 15 ? 15 : litLen) << 4);
if (litLen >= 15) { let rem = litLen - 15; while (rem >= 255) { out.push(255); rem -= 255; } out.push(rem); }
for (let k = anchor; k < n; k++) out.push(src[k]);
const dec = new Uint8Array(n);
let pos = 0, dpos = 0;
while (pos < out.length) {
const tok = out[pos++];
let ll = tok >>> 4;
if (ll === 15) { while (true) { const b = out[pos++]; ll += b; if (b !== 255) break; } }
for (let k = 0; k < ll; k++) dec[dpos++] = out[pos++];
if (pos >= out.length) break;
const off = out[pos] | (out[pos+1] << 8); pos += 2;
let ml = (tok & 0x0f) + 4;
if ((tok & 0x0f) === 15) { while (true) { const b = out[pos++]; ml += b; if (b !== 255) break; } }
const start = dpos - off;
for (let k = 0; k < ml; k++) dec[dpos++] = dec[start + k];
}
return ${dpos}:${fnv1a64(dec)};
}
function benchChacha20() {
const n = 1024 * 1024;
const key = Array.from({length: 8}, (_, i) => (0x03020100 + Math.imul(i, 0x04040404)) >>> 0);
const nonce = [0x00000000, 0x4a000000, 0x00000000];
const rotl = (v, c) => ((v << c) | (v >>> (32 - c))) >>> 0;
const qr = (s, a, b, c, d) => {
s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl(s[d] ^ s[a], 16);
s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl(s[b] ^ s[c], 12);
s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl(s[d] ^ s[a], 8);
s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl(s[b] ^ s[c], 7);
};
const enc = new Uint8Array(n);
const w = new Uint32Array(16);
for (let blk = 0; blk < n / 64; blk++) {
const init = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574, ...key, (1 + blk) >>> 0, ...nonce];
for (let i = 0; i < 16; i++) w[i] = init[i];
for (let r = 0; r < 10; r++) {
qr(w,0,4,8,12); qr(w,1,5,9,13); qr(w,2,6,10,14); qr(w,3,7,11,15);
qr(w,0,5,10,15); qr(w,1,6,11,12); qr(w,2,7,8,13); qr(w,3,4,9,14);
}
for (let i = 0; i < 16; i++) {
const word = (w[i] + init[i]) >>> 0;
const base = blk * 64 + i * 4;
enc[base] = ((base * 31 + 17) & 0xff) ^ (word & 0xff);
enc[base+1] = (((base+1) * 31 + 17) & 0xff) ^ ((word >>> 8) & 0xff);
enc[base+2] = (((base+2) * 31 + 17) & 0xff) ^ ((word >>> 16) & 0xff);
enc[base+3] = (((base+3) * 31 + 17) & 0xff) ^ ((word >>> 24) & 0xff);
}
}
return fnv1a64(enc).toString();
}
function benchAhoCorasick() {
const goto = [new Map()], fail =, out = [[]];
for (let pid = 0; pid < 1000; pid++) {
const p = "pat" + String(pid).padStart(3, "0");
let node = 0;
for (let j = 0; j < p.length; j++) {
const c = p.charCodeAt(j);
if (!goto[node].has(c)) {
goto[node].set(c, goto.length);
goto.push(new Map()); fail.push(0); out.push([]);
}
node = goto[node].get(c);
}
out[node].push(pid);
}
const q = [];
for (const nxt of goto[0].values()) q.push(nxt);
for (let head = 0; head < q.length; head++) {
const r = q[head];
for (const [c, u] of goto[r].entries()) {
q.push(u);
let f = fail[r];
while (f > 0 && !goto[f].has(c)) f = fail[f];
fail[u] = goto[f].get(c) || 0;
out[u] = out[u].concat(out[fail[u]]);
}
}
const n = 1024 * 1024;
let chunk = "";
for (let i = 0; i < 1000; i++) chunk += "xxpat" + String(i).padStart(3, "0") + "yy";
const text = chunk.repeat(Math.ceil(n / chunk.length)).slice(0, n);
let node = 0, matches = 0;
for (let i = 0; i < text.length; i++) {
const c = text.charCodeAt(i);
while (node > 0 && !goto[node].has(c)) node = fail[node];
if (goto[node].has(c)) node = goto[node].get(c);
matches += out[node].length;
}
return String(matches);
}
function benchRadixSortU32() {
const n = 100000;
let xs = new Uint32Array(n);
let x = 0x9e3779b9 >>> 0;
for (let i = 0; i < n; i++) {
x = (Math.imul(x, 1664525) + 1013904223) >>> 0;
xs[i] = x;
}
for (const shift of) {
const buckets = Array.from({length: 256}, () => []);
for (let i = 0; i < n; i++) buckets[(xs[i] >>> shift) & 0xff].push(xs[i]);
let k = 0;
for (let b = 0; b < 256; b++) {
const bk = buckets[b];
for (let j = 0; j < bk.length; j++) xs[k++] = bk[j];
}
}
return (BigInt(xs[0]) + BigInt(xs[50000]) + BigInt(xs[99999])).toString();
}
const fns = {
xxhash64: benchXxhash64,
lz4: benchLz4,
chacha20: benchChacha20,
aho_corasick: benchAhoCorasick,
radix_sort_u32: benchRadixSortU32,
};
console.log(fnsprocess.argv[2]);
