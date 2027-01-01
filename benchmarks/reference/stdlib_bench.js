#!/usr/bin/env node
"use strict";
// Reference implementations for the stdlib micro-benchmarks (Node side).
// Pure-JS XXH64 (BigInt), LZ4 block codec, ChaCha20 (RFC 8439),
// Aho-Corasick, and a radix-sort checksum, generating exactly the same
// inputs as the Lateralus benchmarks so outputs can be cross-checked.

function byteAt(i) {
  return (Math.imul(i, 2654435761) >>> 16) & 0xff;
}
function genBytes(n, offset = 0) {
  const out = Buffer.alloc(n);
  for (let i = 0; i < n; i++) out[i] = byteAt(i + offset);
  return out;
}

// ---------------------------------------------------------------- XXH64
const M64 = (1n << 64n) - 1n;
const P1 = 11400714785074694791n, P2 = 14029467366897019727n,
      P3 = 1609587929392839161n, P4 = 9650029242287828579n,
      P5 = 2870177450012600261n;
function rotl64(x, r) { return ((x << BigInt(r)) | (x >> BigInt(64 - r))) & M64; }
function round64(acc, inp) {
  acc = (acc + inp * P2) & M64;
  acc = rotl64(acc, 31);
  return (acc * P1) & M64;
}
function merge64(acc, val) {
  val = round64(0n, val);
  acc ^= val;
  return (acc * P1 + P4) & M64;
}
function xxh64(buf, seed = 0n) {
  const n = buf.length;
  let i = 0;
  let h;
  const u64 = (o) => buf.readBigUInt64LE(o);
  const u32 = (o) => BigInt(buf.readUInt32LE(o));
  if (n >= 32) {
    let v1 = (seed + P1 + P2) & M64, v2 = (seed + P2) & M64,
        v3 = seed & M64, v4 = (seed - P1) & M64;
    while (i + 32 <= n) {
      v1 = round64(v1, u64(i)); v2 = round64(v2, u64(i + 8));
      v3 = round64(v3, u64(i + 16)); v4 = round64(v4, u64(i + 24));
      i += 32;
    }
    h = (rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18)) & M64;
    h = merge64(h, v1); h = merge64(h, v2); h = merge64(h, v3); h = merge64(h, v4);
  } else {
    h = (seed + P5) & M64;
  }
  h = (h + BigInt(n)) & M64;
  while (i + 8 <= n) {
    const k = round64(0n, u64(i));
    h ^= k;
    h = (rotl64(h, 27) * P1 + P4) & M64;
    i += 8;
  }
  if (i + 4 <= n) {
    h ^= (u32(i) * P1) & M64;
    h = (rotl64(h, 23) * P2 + P3) & M64;
    i += 4;
  }
  while (i < n) {
    h ^= (BigInt(buf[i]) * P5) & M64;
    h = (rotl64(h, 11) * P1) & M64;
    i += 1;
  }
  h ^= h >> 33n; h = (h * P2) & M64;
  h ^= h >> 29n; h = (h * P3) & M64;
  h ^= h >> 32n;
  return h;
}
function fnv1a64(buf) {
  let h = 0xcbf29ce484222325n;
  for (const b of buf) {
    h ^= BigInt(b);
    h = (h * 0x100000001b3n) & M64;
  }
  return h;
}

// ---------------------------------------------------------------- LZ4 block
function lz4Compress(src) {
  const n = src.length;
  const out = [];
  const table = new Map();
  let anchor = 0, i = 0;
  const pushLenExt = (rem) => { while (rem >= 255) { out.push(255); rem -= 255; } out.push(rem); };
  while (i + 4 <= n) {
    const key = src.readUInt32LE(i);
    const cand = table.has(key) ? table.get(key) : -1;
    table.set(key, i);
    if (cand >= 0 && i - cand <= 65535) {
      let mlen = 4;
      while (i + mlen < n && src[cand + mlen] === src[i + mlen]) mlen++;
      const litLen = i - anchor;
      const mcode = mlen - 4;
      out.push((Math.min(litLen, 15) << 4) | Math.min(mcode, 15));
      if (litLen >= 15) pushLenExt(litLen - 15);
      for (let k = anchor; k < i; k++) out.push(src[k]);
      out.push((i - cand) & 0xff, ((i - cand) >> 8) & 0xff);
      if (mcode >= 15) pushLenExt(mcode - 15);
      i += mlen;
      anchor = i;
    } else {
      i += 1;
    }
  }
  const litLen = n - anchor;
  out.push(Math.min(litLen, 15) << 4);
  if (litLen >= 15) pushLenExt(litLen - 15);
  for (let k = anchor; k < n; k++) out.push(src[k]);
  return Buffer.from(out);
}
function lz4Decompress(src) {
  const out = [];
  let i = 0;
  const n = src.length;
  while (i < n) {
    const token = src[i++];
    let litLen = token >> 4;
    if (litLen === 15) { let b; do { b = src[i++]; litLen += b; } while (b === 255); }
    for (let k = 0; k < litLen; k++) out.push(src[i++]);
    if (i >= n) break;
    const offset = src[i] | (src[i + 1] << 8);
    i += 2;
    let mlen = token & 0xf;
    if (mlen === 15) { let b; do { b = src[i++]; mlen += b; } while (b === 255); }
    mlen += 4;
    const start = out.length - offset;
    for (let k = 0; k < mlen; k++) out.push(out[start + k]);
  }
  return Buffer.from(out);
}

// ---------------------------------------------------------------- ChaCha20
function rotl32(v, r) { return ((v << r) | (v >>> (32 - r))) >>> 0; }
function quarter(s, a, b, c, d) {
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 16);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 12);
  s[a] = (s[a] + s[b]) >>> 0; s[d] = rotl32(s[d] ^ s[a], 8);
  s[c] = (s[c] + s[d]) >>> 0; s[b] = rotl32(s[b] ^ s[c], 7);
}
function chacha20Xor(key, nonce, counter, data) {
  const consts = Buffer.from("expand 32-byte k");
  const u32 = (buf, o) => buf.readUInt32LE(o);
  const base = [
    u32(consts, 0), u32(consts, 4), u32(consts, 8), u32(consts, 12),
    u32(key, 0), u32(key, 4), u32(key, 8), u32(key, 12),
    u32(key, 16), u32(key, 20), u32(key, 24), u32(key, 28),
    counter, u32(nonce, 0), u32(nonce, 4), u32(nonce, 8),
  ];
  const out = Buffer.alloc(data.length);
  let ctr = counter;
  for (let off = 0; off < data.length; off += 64) {
    const st = base.slice();
    st[12] = ctr;
    const init = st.slice();
    for (let r = 0; r < 10; r++) {
      quarter(st, 0, 4, 8, 12); quarter(st, 1, 5, 9, 13);
      quarter(st, 2, 6, 10, 14); quarter(st, 3, 7, 11, 15);
      quarter(st, 0, 5, 10, 15); quarter(st, 1, 6, 11, 12);
      quarter(st, 2, 7, 8, 13); quarter(st, 3, 4, 9, 14);
    }
    for (let j = 0; j < 16; j++) {
      const word = (st[j] + init[j]) >>> 0;
      const avail = data.length - off - j * 4;
      const take = Math.max(0, Math.min(4, avail));
      for (let k = 0; k < take; k++) {
        out[off + j * 4 + k] = data[off + j * 4 + k] ^ ((word >>> (8 * k)) & 0xff);
      }
    }
    ctr++;
  }
  return out;
}

// ---------------------------------------------------------------- Aho-Corasick
function acCount(patterns, text) {
  const goto = [new Map()], fail = [0], out = [[]];
  patterns.forEach((pat, pid) => {
    let node = 0;
    for (const ch of pat) {
      if (!goto[node].has(ch)) {
        goto[node].set(ch, goto.length);
        goto.push(new Map()); fail.push(0); out.push([]);
      }
      node = goto[node].get(ch);
    }
    out[node].push(pid);
  });
  const q = [];
  for (const v of goto[0].values()) { fail[v] = 0; q.push(v); }
  while (q.length) {
    const u = q.shift();
    for (const [ch, v] of goto[u]) {
      q.push(v);
      let f = fail[u];
      while (f > 0 && !goto[f].has(ch)) f = fail[f];
      let fb = goto[f].has(ch) ? goto[f].get(ch) : 0;
      if (fb === v) fb = 0;
      fail[v] = fb;
      out[v] = out[v].concat(out[fb]);
    }
  }
  let count = 0, node = 0;
  for (const ch of text) {
    while (node > 0 && !goto[node].has(ch)) node = fail[node];
    node = goto[node].has(ch) ? goto[node].get(ch) : 0;
    count += out[node].length;
  }
  return count;
}

// ---------------------------------------------------------------- benchmarks
const benches = {
  stdlib_xxhash() {
    console.log(xxh64(genBytes(2097152)).toString());
  },
  stdlib_lz4() {
    const block = genBytes(65536);
    const data = Buffer.concat(Array(64).fill(block));
    const restored = lz4Decompress(lz4Compress(data));
    console.log(restored.length);
    console.log(fnv1a64(restored).toString());
  },
  stdlib_chacha20() {
    const key = genBytes(32, 1000);
    const nonce = genBytes(12, 2000);
    const data = genBytes(1048576);
    console.log(fnv1a64(chacha20Xor(key, nonce, 1, data)).toString());
  },
  stdlib_radix_sort() {
    const keys = Array.from({ length: 100000 }, (_, i) => Math.imul(i, 2654435761) >>> 0);
    keys.sort((a, b) => a - b);
    let h = 0;
    for (const v of keys) h = (h * 1000003 + (v % 100000)) % 999999937;
    console.log(h);
    console.log(keys[0]);
    console.log(keys[99999]);
  },
  stdlib_aho_corasick() {
    const patterns = Array.from({ length: 1000 }, (_, p) => "pat" + p);
    let text = "", g = 0;
    for (let b = 0; b < 1024; b++) {
      for (let k = 0; k < 1000; k++) {
        text += String.fromCharCode(97 + ((Math.imul(g, 2654435761) >>> 16) % 26));
        g++;
      }
      text += "pat" + (b % 1000) + " ";
    }
    console.log(text.length);
    console.log(acCount(patterns, text));
  },
};

if (require.main === module) {
  benches[process.argv[2]]();
}
module.exports = { xxh64, lz4Compress, lz4Decompress, chacha20Xor, fnv1a64, acCount };
