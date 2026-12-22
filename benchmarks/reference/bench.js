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

// ---------------------------------------------------------------------------
// Stdlib micro-benchmarks — pure JS ports byte/string-identical to the
// Python references and the .ltl combined file (benchmarks/src/stdlib.ltl).
// ---------------------------------------------------------------------------

// Deterministic 256-byte seed block (same formula in every backend).
function seedBlock() {
  const b = Buffer.alloc(256);
  for (let i = 0; i < 256; i++) b[i] = (i * 31) % 256;
  return b;
}

// Grow to exactly n bytes by repeated doubling (n is a power of two here).
function grow(base, n) {
  let out = base;
  while (out.length < n) out = Buffer.concat([out, out]);
  return out.subarray(0, n);
}

// Canonical XXH64 (Cyan4973) — matches the C xxhash module bit-for-bit.
const XXH_P1 = 0x9E3779B185EBCA87n, XXH_P2 = 0xC2B2AE3D27D4EB4Fn,
      XXH_P3 = 0x165667B19E3779F9n, XXH_P4 = 0x85EBCA77C2B2AE63n,
      XXH_P5 = 0x27D4EB2F165667C5n, M64 = (1n << 64n) - 1n;

function rotl64(v, r) {
  return ((v << BigInt(r)) | (v >> BigInt(64 - r))) & M64;
}

function xxh64Round(acc, input) {
  return (rotl64((acc + ((input * XXH_P2) & M64)) & M64, 31) * XXH_P1) & M64;
}

function xxh64(data, seed = 0n) {
  const n = data.length;
  let i = 0, h;
  const read64 = (p) => data.readBigUInt64LE(p);
  const mergeRound = (acc, val) => {
    acc ^= xxh64Round(0n, val);
    return (acc * XXH_P1 + XXH_P4) & M64;
  };
  if (n >= 32) {
    let v1 = (seed + XXH_P1 + XXH_P2) & M64;
    let v2 = (seed + XXH_P2) & M64;
    let v3 = seed;
    let v4 = (seed - XXH_P1) & M64;
    for (; i <= n - 32; i += 32) {
      v1 = xxh64Round(v1, read64(i));
      v2 = xxh64Round(v2, read64(i + 8));
      v3 = xxh64Round(v3, read64(i + 16));
      v4 = xxh64Round(v4, read64(i + 24));
    }
    h = (rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18)) & M64;
    h = mergeRound(h, v1);
    h = mergeRound(h, v2);
    h = mergeRound(h, v3);
    h = mergeRound(h, v4);
  } else {
    h = (seed + XXH_P5) & M64;
  }
  h = (h + BigInt(n)) & M64;
  for (; i + 8 <= n; i += 8) {
    const k1 = read64(i);
    h = (rotl64(h ^ xxh64Round(0n, k1), 27) * XXH_P1 + XXH_P4) & M64;
  }
  if (i + 4 <= n) {
    h = (rotl64(h ^ ((BigInt(data.readUInt32LE(i)) * XXH_P1) & M64), 23) * XXH_P2 + XXH_P3) & M64;
    i += 4;
  }
  while (i < n) {
    h = (rotl64(h ^ ((BigInt(data[i]) * XXH_P5) & M64), 11) * XXH_P1) & M64;
    i++;
  }
  h ^= h >> 33n;
  h = (h * XXH_P2) & M64;
  h ^= h >> 29n;
  h = (h * XXH_P3) & M64;
  h ^= h >> 32n;
  return h;
}

function xxhash64() {
  const data = grow(seedBlock(), 2 << 20);
  return `xxhash64 ${xxh64(data)}`;
}

// LZ4 block compressor — byte-identical port of liblz4 1.10.0
// LZ4_compress_default (byU32 path, acceleration 1).
const MINMATCH = 4, MFLIMIT = 12, LASTLITERALS = 5;
const LZ4_DISTANCE_MAX = 65535, LZ4_HASHLOG = 12, LZ4_SKIP_TRIGGER = 6;

function lz4HashPosition(buf, p) {
  // LZ4_hash5, little-endian: (U64)((seq << 24) * 889523592379) >> (64 - hashLog)
  // The multiply wraps at 64 bits (C U64 arithmetic) before the shift.
  const seq = buf.readBigUInt64LE(p);
  return Number((((seq << 24n) * 889523592379n) & M64) >> 52n);
}

function lz4Read32(buf, p) {
  return buf[p] | (buf[p + 1] << 8) | (buf[p + 2] << 16) | (buf[p + 3] << 24);
}

function lz4Count(buf, p, m, limit) {
  let len = 0;
  while (p < limit && m < limit && buf[p] === buf[m]) { p++; m++; len++; }
  return len;
}

function lz4CompressBlock(src) {
  const n = src.length;
  const out = [];
  const table = new Uint32Array(1 << LZ4_HASHLOG); // zeroed; index 0 is a real candidate
  const mflimitPlusOne = n - MFLIMIT + 1;
  const matchlimit = n - LASTLITERALS;

  // _last_literals target: emit the tail from `anchor` as a literal run.
  const lastLiterals = (anchor) => {
    const lastRun = n - anchor;
    out.push((lastRun >= 15 ? 15 : lastRun) << 4);
    if (lastRun >= 15) {
      let len = lastRun - 15;
      while (len >= 255) { out.push(255); len -= 255; }
      out.push(len);
    }
    for (let i = anchor; i < n; i++) out.push(src[i]);
  };

  if (n < MFLIMIT + 1) { lastLiterals(0); return Buffer.from(out); }

  let ip = 1, anchor = 0, token, forwardH;
  table[lz4HashPosition(src, 0)] = 0;
  forwardH = lz4HashPosition(src, 1);

  main: for (;;) {
    let searchMatchNb = 1 << LZ4_SKIP_TRIGGER;
    let step = 1;
    let forwardIp = ip;
    let matchIndex, match, offset;

    for (;;) {
      const h = forwardH;
      const current = forwardIp;
      matchIndex = table[h];
      ip = forwardIp;
      forwardIp += step;
      step = searchMatchNb++ >> LZ4_SKIP_TRIGGER;
      if (forwardIp > mflimitPlusOne) break main;
      match = matchIndex;
      forwardH = lz4HashPosition(src, forwardIp);
      table[h] = current;
      if (matchIndex + LZ4_DISTANCE_MAX < current) continue;
      if (lz4Read32(src, match) === lz4Read32(src, ip)) { offset = current - matchIndex; break; }
    }

    // Catch up (extend the match backwards while bytes agree)
    if (match > 0 && src[ip - 1] === src[match - 1]) {
      do {
        ip--; match--;
      } while (ip > anchor && match > 0 && src[ip - 1] === src[match - 1]);
    }

    // Encode literals
    const litLength = ip - anchor;
    token = out.length;
    out.push(0);
    if (litLength >= 15) {
      out[token] = 15 << 4;
      let len = litLength - 15;
      while (len >= 255) { out.push(255); len -= 255; }
      out.push(len);
    } else {
      out[token] = litLength << 4;
    }
    for (let i = anchor; i < ip; i++) out.push(src[i]);

    // _next_match: encode offset, then match length, then advance ip
    nextMatch: for (;;) {
      const dist = ip - match;
      out.push(dist & 255, (dist >> 8) & 255);
      let matchCode = lz4Count(src, ip + MINMATCH, match + MINMATCH, matchlimit);
      ip += matchCode + MINMATCH;
      if (matchCode >= 15) {
        out[token] += 15;
        matchCode -= 15;
        while (matchCode >= 4 * 255) { out.push(255, 255, 255, 255); matchCode -= 4 * 255; }
        for (let k = 0; k < ((matchCode / 255) | 0); k++) out.push(255);
        out.push(matchCode % 255);
      } else {
        out[token] += matchCode;
      }

      anchor = ip;
      if (ip >= mflimitPlusOne) break main;

      // Fill table
      table[lz4HashPosition(src, ip - 2)] = ip - 2;

      // Test next position (zero-literal match continuation)
      {
        const h = lz4HashPosition(src, ip);
        const current = ip;
        matchIndex = table[h];
        match = matchIndex;
        table[h] = current;
        if (matchIndex < current &&
            matchIndex + LZ4_DISTANCE_MAX >= current &&
            lz4Read32(src, match) === lz4Read32(src, ip)) {
          token = out.length;
          out.push(0);
          continue nextMatch; // zero literals, straight to offset + match length
        }
      }

      // Prepare next loop
      forwardH = lz4HashPosition(src, ++ip);
      continue main;
    }
  }

  lastLiterals(anchor);
  return Buffer.from(out);
}

// Canonical LZ4 block decoder (used to verify the round-trip).
function lz4DecompressBlock(src) {
  const out = [];
  let ip = 0;
  while (ip < src.length) {
    const token = src[ip++];
    let litLen = token >> 4;
    if (litLen === 15) {
      let b;
      do { b = src[ip++]; litLen += b; } while (b === 255);
    }
    for (let i = 0; i < litLen; i++) out.push(src[ip++]);
    if (ip >= src.length) break;
    const offset = src[ip] | (src[ip + 1] << 8);
    ip += 2;
    let matchLen = token & 15;
    if (matchLen === 15) {
      let b;
      do { b = src[ip++]; matchLen += b; } while (b === 255);
    }
    matchLen += 4;
    for (let i = 0; i < matchLen; i++) out.push(out[out.length - offset]);
  }
  return Buffer.from(out);
}

function lz4() {
  const data = grow(seedBlock(), 4 << 20);
  const raw = lz4CompressBlock(data);
  // python-lz4 4.x block format stores the uncompressed size first
  // (store_size=True default) — mirror it so clen matches across backends.
  const c = Buffer.alloc(raw.length + 4);
  c.writeUInt32LE(data.length, 0);
  raw.copy(c, 4);
  const dd = lz4DecompressBlock(raw);
  const ok = Buffer.compare(dd, data) === 0;
  return `lz4 ok=${ok} clen=${c.length} digest=${xxh64(dd)}`;
}

// ChaCha20 (RFC 8439), initial counter selectable (0 here, like pycryptodome).
function rotl32(x, r) {
  return ((x << r) | (x >>> (32 - r))) >>> 0;
}

function chacha20Block(key, nonce, counter) {
  const st = new Uint32Array(16);
  st[0] = 0x61707865; st[1] = 0x3320646e; st[2] = 0x79622d32; st[3] = 0x6b206574;
  for (let i = 0; i < 8; i++) st[4 + i] = key.readUInt32LE(i * 4);
  st[12] = counter >>> 0;
  for (let i = 0; i < 3; i++) st[13 + i] = nonce.readUInt32LE(i * 4);
  const x = new Uint32Array(st);
  const qr = (a, b, c, d) => {
    x[a] = (x[a] + x[b]) >>> 0; x[d] ^= x[a]; x[d] = rotl32(x[d], 16);
    x[c] = (x[c] + x[d]) >>> 0; x[b] ^= x[c]; x[b] = rotl32(x[b], 12);
    x[a] = (x[a] + x[b]) >>> 0; x[d] ^= x[a]; x[d] = rotl32(x[d], 8);
    x[c] = (x[c] + x[d]) >>> 0; x[b] ^= x[c]; x[b] = rotl32(x[b], 7);
  };
  for (let r = 0; r < 10; r++) {
    qr(0, 4, 8, 12); qr(1, 5, 9, 13); qr(2, 6, 10, 14); qr(3, 7, 11, 15);
    qr(0, 5, 10, 15); qr(1, 6, 11, 12); qr(2, 7, 8, 13); qr(3, 4, 9, 14);
  }
  const out = Buffer.alloc(64);
  for (let i = 0; i < 16; i++) out.writeUInt32LE((x[i] + st[i]) >>> 0, i * 4);
  return out;
}

function chacha20Encrypt(key, nonce, counter, data) {
  const out = Buffer.alloc(data.length);
  let off = 0, ctr = counter;
  while (off < data.length) {
    const ks = chacha20Block(key, nonce, ctr);
    const take = Math.min(64, data.length - off);
    for (let j = 0; j < take; j++) out[off + j] = data[off + j] ^ ks[j];
    off += 64; ctr++;
  }
  return out;
}

function chacha20() {
  const data = grow(seedBlock(), 1 << 20);
  const key = seedBlock().subarray(0, 32);
  const nonce = seedBlock().subarray(0, 12);
  const ct = chacha20Encrypt(key, nonce, 0, data);
  return `chacha20 len=${ct.length} head=${ct.subarray(0, 16).toString('hex')} digest=${xxh64(ct)}`;
}

// Aho-Corasick — same automaton semantics as stdlib/aho_corasick.ltl
// find_all: every (pattern, end-position) pair, overlaps included.
function ahoCorasickCount(patterns, text) {
  const gotoArr = [{}];
  const failArr = [0];
  const outputArr = [[]];
  for (let i = 0; i < patterns.length; i++) {
    const p = patterns[i];
    let node = 0;
    for (let j = 0; j < p.length; j++) {
      const c = p.charCodeAt(j);
      if (gotoArr[node][c] === undefined) {
        gotoArr.push({});
        failArr.push(0);
        outputArr.push([]);
        gotoArr[node][c] = gotoArr.length - 1;
      }
      node = gotoArr[node][c];
    }
    outputArr[node].push(i);
  }
  const q = [];
  for (const c in gotoArr[0]) { const v = gotoArr[0][c]; q.push(v); }
  while (q.length) {
    const v = q.shift();
    for (const c in gotoArr[v]) {
      const u = gotoArr[v][c];
      q.push(u);
      let f = failArr[v];
      while (f && gotoArr[f][c] === undefined) f = failArr[f];
      failArr[u] = gotoArr[f][c] !== undefined ? gotoArr[f][c] : 0;
      outputArr[u] = outputArr[u].concat(outputArr[failArr[u]]);
    }
  }
  let node = 0, hits = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    while (node && gotoArr[node][c] === undefined) node = failArr[node];
    node = gotoArr[node][c] !== undefined ? gotoArr[node][c] : 0;
    hits += outputArr[node].length;
  }
  return hits;
}

function aho_corasick() {
  const pats = [];
  for (let i = 0; i < 1000; i++) pats.push("pa" + (1000 + i));
  let tb = Buffer.from(pats.slice(0, 30).join(""), "latin1");
  const filler = Buffer.alloc(76);
  for (let f = 0; f < 76; f++) filler[f] = 120 + (f % 7);
  tb = Buffer.concat([tb, filler]);
  const text = grow(tb, 1 << 20);
  return `aho_corasick hits=${ahoCorasickCount(pats, text.toString("latin1"))}`;
}

// LSD byte radix sort for u32 keys (stable, deterministic).
function radixSortU32(keys) {
  let arr = keys.slice();
  let out = new Array(arr.length);
  for (const shift of [0, 8, 16, 24]) {
    const cnt = new Uint32Array(256);
    for (let i = 0; i < arr.length; i++) cnt[(arr[i] >>> shift) & 0xff]++;
    let total = 0;
    for (let i = 0; i < 256; i++) { const t = cnt[i]; cnt[i] = total; total += t; }
    for (let i = 0; i < arr.length; i++) {
      const b = (arr[i] >>> shift) & 0xff;
      out[cnt[b]++] = arr[i];
    }
    const tmp = arr; arr = out; out = tmp;
  }
  return arr;
}

function radix_sort_u32() {
  const keys = [];
  for (let i = 0; i < 100000; i++) keys.push((i * 2654435761 + 12345) % 4294967296);
  const s = radixSortU32(keys);
  let ok = true;
  for (let k = 1; k < s.length; k++) if (s[k] < s[k - 1]) { ok = false; break; }
  return `radix_sort_u32 ok=${ok} head=${s[0]},${s[1]},${s[2]},${s[3]} tail=${s[99996]},${s[99997]},${s[99998]},${s[99999]}`;
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  xxhash64: xxhash64,
  lz4: lz4,
  chacha20: chacha20,
  aho_corasick: aho_corasick,
  radix_sort_u32: radix_sort_u32,
};

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
