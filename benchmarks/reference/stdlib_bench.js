/**
 * benchmarks/reference/stdlib_bench.js — Node.js reference for the stdlib micro-benchmarks.
 *
 * Mirrors the Lateralus stdlib implementations byte-for-byte:
 *   xxhash      → stdlib/xxhash.ltl        (XXH64)
 *   lz4         → stdlib/lz4.ltl           (LZ4 block format)
 *   chacha20    → stdlib/chacha20.ltl      (ChaCha20 stream)
 *   aho_corasick → stdlib/aho_corasick.ltl  (multi-pattern matcher)
 *   radix_sort  → stdlib/radix_sort.ltl    (LSD byte radix, 4 passes)
 *
 * The data generators are shared with the Lateralus and Python references so
 * all three backends hash / compress / encrypt byte-identical inputs.
 */
'use strict';

const MASK64 = 0xFFFFFFFFFFFFFFFFn;
const MASK32 = 0xFFFFFFFFn;

// ============================================================== xxhash (XXH64)
const XXH_P1 = 0x9E3779B185EBCA87n;
const XXH_P2 = 0xC2B2AE3D27D4EB4Fn;
const XXH_P3 = 0x165667B19E3779F9n;
const XXH_P4 = 0x85EBCA77C2B2AE63n;
const XXH_P5 = 0x27D4EB2F165667C5n;

const u64 = (x) => BigInt.asUintN(64, x);

function rotl64(v, r) {
  const v2 = u64(v);
  return u64((v2 << BigInt(r)) | (v2 >> BigInt(64 - r)));
}

function rdU64(buf, i) {
  let v = 0n;
  for (let k = 7; k >= 0; k--) v = (v << 8n) | BigInt(buf[i + k]);
  return v;
}

function rdU32(buf, i) {
  return (BigInt(buf[i]) | (BigInt(buf[i + 1]) << 8n) |
          (BigInt(buf[i + 2]) << 16n) | (BigInt(buf[i + 3]) << 24n));
}

function round64(acc, inp) {
  acc = u64(acc + u64(inp * XXH_P2));
  acc = rotl64(acc, 31);
  return u64(acc * XXH_P1);
}

function mergeRound(acc, val) {
  val = round64(0n, val);
  acc = u64(acc ^ val);
  return u64(u64(acc * XXH_P1) + XXH_P4);
}

function xxh64(buf, seed = 0n) {
  const n = buf.length;
  let h = 0n;
  let i = 0;
  if (n >= 32) {
    let v1 = u64(seed + XXH_P1 + XXH_P2);
    let v2 = u64(seed + XXH_P2);
    let v3 = u64(seed);
    let v4 = u64(seed - XXH_P1);
    while (i + 32 <= n) {
      v1 = round64(v1, rdU64(buf, i));
      v2 = round64(v2, rdU64(buf, i + 8));
      v3 = round64(v3, rdU64(buf, i + 16));
      v4 = round64(v4, rdU64(buf, i + 24));
      i += 32;
    }
    h = u64(rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18));
    h = mergeRound(h, v1);
    h = mergeRound(h, v2);
    h = mergeRound(h, v3);
    h = mergeRound(h, v4);
  } else {
    h = u64(seed + XXH_P5);
  }
  h = u64(h + BigInt(n));
  while (i + 8 <= n) {
    const k1 = round64(0n, rdU64(buf, i));
    h = rotl64(h ^ k1, 27);
    h = u64(u64(h * XXH_P1) + XXH_P4);
    i += 8;
  }
  if (i + 4 <= n) {
    h = u64(h ^ u64(rdU32(buf, i) * XXH_P1));
    h = rotl64(h, 23);
    h = u64(u64(h * XXH_P2) + XXH_P3);
    i += 4;
  }
  while (i < n) {
    h = u64(h ^ u64(BigInt(buf[i]) * XXH_P5));
    h = u64(rotl64(h, 11) * XXH_P1);
    i += 1;
  }
  h = u64(h ^ (h >> 33n));
  h = u64(h * XXH_P2);
  h = u64(h ^ (h >> 29n));
  h = u64(h * XXH_P3);
  h = u64(h ^ (h >> 32n));
  return h;
}

// ==================================================================== lz4 block
const LZ4_MINMATCH = 4;
const LZ4_HASH_BITS = 12;
const LZ4_HASH_SIZE = 4096;
const LZ4_HASH_MASK = 4095;
const LZ4_MF_LIMIT = 12;
const LZ4_LAST_LITS = 5;
const LZ4_MAXD = 65535;

function lz4Hash4(buf, i) {
  const v = (buf[i] | (buf[i + 1] << 8) | (buf[i + 2] << 16) | (buf[i + 3] << 24)) >>> 0;
  return Math.floor((v * 2654435761) / (2 ** (32 - LZ4_HASH_BITS))) & LZ4_HASH_MASK;
}

function lz4EmitVarLen(out, v) {
  while (v >= 255) { out.push(255); v -= 255; }
  out.push(v);
  return out;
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
      lz4EmitVarLen(out, litLen - 15);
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
      while (i + mlen < n - LZ4_LAST_LITS && src[refPos + mlen] === src[i + mlen]) mlen++;
      const litLen = i - anchor;
      const mlenT = mlen - LZ4_MINMATCH;
      const tLit = litLen > 15 ? 15 : litLen;
      const tM = mlenT > 15 ? 15 : mlenT;
      out.push(((tLit << 4) | tM) & 0xFF);
      if (litLen >= 15) lz4EmitVarLen(out, litLen - 15);
      for (let k2 = 0; k2 < litLen; k2++) out.push(src[anchor + k2]);
      const off = i - refPos;
      out.push(off & 0xFF, (off >> 8) & 0xFF);
      if (mlenT >= 15) lz4EmitVarLen(out, mlenT - 15);
      i += mlen;
      anchor = i;
    } else {
      i += 1;
    }
  }
  const litLen = n - anchor;
  if (litLen >= 15) {
    out.push(0xF0);
    lz4EmitVarLen(out, litLen - 15);
  } else {
    out.push((litLen << 4) & 0xFF);
  }
  for (let k3 = 0; k3 < litLen; k3++) out.push(src[anchor + k3]);
  return out;
}

function lz4Decompress(src) {
  const n = src.length;
  const out = [];
  let i = 0;
  while (i < n) {
    const tok = src[i];
    i += 1;
    let litLen = (tok >> 4) & 0x0F;
    if (litLen === 15) {
      let more = true;
      while (more) {
        const b = src[i];
        i += 1;
        litLen += b;
        if (b !== 255) more = false;
      }
    }
    for (let k = 0; k < litLen; k++) out.push(src[i + k]);
    i += litLen;
    if (i >= n) return out;
    const off = src[i] | (src[i + 1] << 8);
    i += 2;
    let mlen = tok & 0x0F;
    if (mlen === 15) {
      let more2 = true;
      while (more2) {
        const b2 = src[i];
        i += 1;
        mlen += b2;
        if (b2 !== 255) more2 = false;
      }
    }
    mlen += LZ4_MINMATCH;
    const start = out.length - off;
    for (let m = 0; m < mlen; m++) out.push(out[start + m]);
  }
  return out;
}

// ===================================================================== chacha20
const CC_CONST = [0x61707865n, 0x3320646En, 0x79622D32n, 0x6B206574n];

const rotl32 = (v, r) => BigInt.asUintN(32, (v << BigInt(r)) | (v >> BigInt(32 - r)));

function rdU32(buf, i) {
  return BigInt.asUintN(32, BigInt(buf[i]) | (BigInt(buf[i + 1]) << 8n) |
                                (BigInt(buf[i + 2]) << 16n) | (BigInt(buf[i + 3]) << 24n));
}

function u32ToLe(v) {
  return [Number(v & 255n), Number((v >> 8n) & 255n),
          Number((v >> 16n) & 255n), Number((v >> 24n) & 255n)];
}

function quarterRound(s, a, b, c, d) {
  s[a] = BigInt.asUintN(32, s[a] + s[b]);
  s[d] = rotl32(s[d] ^ s[a], 16);
  s[c] = BigInt.asUintN(32, s[c] + s[d]);
  s[b] = rotl32(s[b] ^ s[c], 12);
  s[a] = BigInt.asUintN(32, s[a] + s[b]);
  s[d] = rotl32(s[d] ^ s[a], 8);
  s[c] = BigInt.asUintN(32, s[c] + s[d]);
  s[b] = rotl32(s[b] ^ s[c], 7);
  return s;
}

function chacha20Block(key, nonce, counter) {
  const state = CC_CONST.slice();
  for (let i = 0; i < 8; i++) state.push(rdU32(key, i * 4));
  state.push(BigInt.asUintN(32, BigInt(counter)));
  for (let i = 0; i < 3; i++) state.push(rdU32(nonce, i * 4));
  const working = state.slice();
  for (let i = 0; i < 10; i++) {
    quarterRound(working, 0, 4, 8, 12);
    quarterRound(working, 1, 5, 9, 13);
    quarterRound(working, 2, 6, 10, 14);
    quarterRound(working, 3, 7, 11, 15);
    quarterRound(working, 0, 5, 10, 15);
    quarterRound(working, 1, 6, 11, 12);
    quarterRound(working, 2, 7, 8, 13);
    quarterRound(working, 3, 4, 9, 14);
  }
  const out = [];
  for (let i = 0; i < 16; i++) out.push(...u32ToLe(BigInt.asUintN(32, working[i] + state[i])));
  return out;
}

function chacha20Xor(key, nonce, initialCounter, data) {
  const out = [];
  const n = data.length;
  let i = 0;
  let counter = initialCounter;
  while (i < n) {
    const ks = chacha20Block(key, nonce, counter);
    const take = n - i < 64 ? n - i : 64;
    for (let j = 0; j < take; j++) out.push(data[i + j] ^ ks[j]);
    i += 64;
    counter += 1;
  }
  return out;
}

// ================================================================= aho-corasick
function acBuild(patterns) {
  const goto_ = [new Map()];
  const fail = [0];
  const output = [[]];
  for (let pi = 0; pi < patterns.length; pi++) {
    const pat = patterns[pi];
    let node = 0;
    for (const ch of pat) {
      const b = ch.codePointAt(0);
      if (goto_[node].has(b)) {
        node = goto_[node].get(b);
      } else {
        goto_.push(new Map());
        fail.push(0);
        output.push([]);
        const newId = goto_.length - 1;
        goto_[node].set(b, newId);
        node = newId;
      }
    }
    output[node] = output[node].concat([pi]);
  }
  const queue = [];
  for (const kk of [...goto_[0].keys()]) {
    const child = goto_[0].get(kk);
    fail[child] = 0;
    queue.push(child);
  }
  while (queue.length > 0) {
    const u = queue.shift();
    for (const c of [...goto_[u].keys()]) {
      const v = goto_[u].get(c);
      queue.push(v);
      let f = fail[u];
      while (f > 0 && !goto_[f].has(c)) f = fail[f];
      let fallback = 0;
      if (goto_[f].has(c) && goto_[f].get(c) !== v) fallback = goto_[f].get(c);
      fail[v] = fallback;
      output[v] = output[v].concat(output[fallback]);
    }
  }
  return { goto: goto_, fail, output };
}

function acFindAll(auto, text) {
  const hits = [];
  let node = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text.codePointAt(i);
    while (node > 0 && !auto.goto[node].has(c)) node = auto.fail[node];
    if (auto.goto[node].has(c)) node = auto.goto[node].get(c);
    for (const pid of auto.output[node]) hits.push([pid, i + 1]);
  }
  return hits;
}

// =================================================================== radix sort
function radixSortU32(xs) {
  if (xs.length === 0) return [];
  let arr = xs.slice();
  for (const shift of [0, 8, 16, 24]) {
    const buckets = Array.from({ length: 256 }, () => []);
    for (const v of arr) buckets[(v >>> shift) & 255].push(v);
    arr = [].concat(...buckets);
  }
  return arr;
}

// ============================================================ shared data inputs
function makeData(n) {
  const out = new Uint8Array(n);
  let x = 12345;
  for (let i = 0; i < n; i++) {
    x = (Math.imul(1103515245, x) + 12345) & 0x7FFFFFFF;
    out[i] = x & 255;
  }
  return Array.from(out);
}

function makeKey() { return Array.from({ length: 32 }, (_, i) => (i * 7 + 3) & 255); }
function makeNonce() { return Array.from({ length: 12 }, (_, i) => (i * 11 + 5) & 255); }
function makePatterns() {
  return ['he', 'she', 'his', 'hers', 'the', 'there', 'his', "she's", 'shed', 'her'];
}
function makeText() { return 'ushers '.repeat(200); }

function makeKeys(n) {
  const out = new Uint32Array(n);
  let x = 2463534242;
  for (let i = 0; i < n; i++) {
    x = (Math.imul(1103515245, x) + 12345) & 0x7FFFFFFF;
    out[i] = x >>> 0;
  }
  return Array.from(out);
}

function checksum(xs) {
  let s = 0;
  for (const x of xs) s = (s + x) >>> 0;
  return s >>> 0;
}

function checksumHits(hits) {
  let s = 0;
  for (const [pid, end] of hits) s = (s + pid * 31 + end) >>> 0;
  return s >>> 0;
}

// ================================================================ the benchmarks
function benchXxh64(n) { return xxh64(makeData(n), 0n); }

function benchLz4(n) {
  const src = makeData(n);
  const packed = lz4Compress(src);
  const back = lz4Decompress(packed);
  return [src.length, packed.length, checksum(back)];
}

function benchChacha20(n) {
  const key = makeKey();
  const nonce = makeNonce();
  const plain = makeData(n);
  const cipher = chacha20Xor(key, nonce, 0, plain);
  const back = chacha20Xor(key, nonce, 0, cipher);
  return [cipher.length, checksum(back), cipher[0], cipher[1]];
}

function benchAho() {
  const patterns = makePatterns();
  const text = makeText();
  const auto = acBuild(patterns);
  const hits = acFindAll(auto, text);
  return [hits.length, checksumHits(hits)];
}

function benchRadix(n) {
  const xs = makeKeys(n);
  const srt = radixSortU32(xs);
  return [srt.length, srt[0], srt[srt.length - 1], checksum(srt)];
}

// 数据规模 —— 三端必须一致(与 Python reference 相同)
// 实测:较大的规模在 Lateralus 解释器里约需 55s,余量太小;这里减半留出余量。
const XXHASH_N = 32768;
const LZ4_N = 65536;
const CHACHA_N = 32768;
const RADIX_N = 100000;

const BENCHMARKS = {
  xxhash: () => benchXxh64(XXHASH_N),
  lz4: () => benchLz4(LZ4_N),
  chacha20: () => benchChacha20(CHACHA_N),
  aho: benchAho,
  radix: () => benchRadix(RADIX_N),
};

const name = process.argv[2] || 'xxhash';
const result = BENCHMARKS[name]();
console.log(
  typeof result === 'bigint'
    ? result.toString()
    : (Array.isArray(result) ? `[${result.join(', ')}]` : String(result))
);
