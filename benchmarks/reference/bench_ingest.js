// Node.js micro-benchmark reference (matching Python bench_ingest.py exactly).

function rotl64(x, r) { return ((x << r) | (x >> (64n - r))) & 0xFFFFFFFFFFFFFFFFn; }
const P1 = 11400714785074694791n, P2 = 14029467366897019727n, P3 = 1609587929392839161n;
const P4 = 9650029242287828579n, P5 = 2870177450012600261n;

function xxhash64(data) {
  const n = data.length;
  let h;
  if (n >= 32) {
    let v1 = (0n + P1 + P2) & 0xFFFFFFFFFFFFFFFFn, v2 = (0n + P2) & 0xFFFFFFFFFFFFFFFFn;
    let v3 = 0n, v4 = (0n - P1) & 0xFFFFFFFFFFFFFFFFn;
    let i = 0;
    while (i <= n - 32) {
      const rd = (o) => BigInt.asUintN(64, BigInt("0x" + Buffer.from(data.subarray(i+o, i+o+8)).reverse().toString("hex") || "0"));
      v1 = (rotl64((v1 + rd(0) * P2) & 0xFFFFFFFFFFFFFFFFn, 31n) * P1) & 0xFFFFFFFFFFFFFFFFn;
      v2 = (rotl64((v2 + rd(8) * P2) & 0xFFFFFFFFFFFFFFFFn, 31n) * P1) & 0xFFFFFFFFFFFFFFFFn;
      v3 = (rotl64((v3 + rd(16) * P2) & 0xFFFFFFFFFFFFFFFFn, 31n) * P1) & 0xFFFFFFFFFFFFFFFFn;
      v4 = (rotl64((v4 + rd(24) * P2) & 0xFFFFFFFFFFFFFFFFn, 31n) * P1) & 0xFFFFFFFFFFFFFFFFn;
      i += 32;
    }
    h = (rotl64(v1,1n) + rotl64(v2,7n) + rotl64(v3,12n) + rotl64(v4,18n)) & 0xFFFFFFFFFFFFFFFFn;
    for (const v of [v1,v2,v3,v4]) h = ((rotl64((h ^ (rotl64(v*P2,31n)*P1)) * P1, 0n) + P4) & 0xFFFFFFFFFFFFFFFFn);
  } else { h = (0n + P5) & 0xFFFFFFFFFFFFFFFFn; }
  h = (h + BigInt(n)) & 0xFFFFFFFFFFFFFFFFn;
  let i = 0;
  while (i + 8 <= n) { const k = BigInt.asUintN(64, BigInt("0x" + Buffer.from(data.subarray(i,i+8)).reverse().toString("hex") || "0")); h = (rotl64((h ^ (rotl64(k*P2,31n)*P1)) * P1, 27n) + P4) & 0xFFFFFFFFFFFFFFFFn; i += 8; }
  while (i + 4 <= n) { const k = BigInt("0x" + Buffer.from(data.subarray(i,i+4)).reverse().toString("hex") || "0"); h = (rotl64((h ^ (k*P1)) * P2, 23n) * P3 + P4) & 0xFFFFFFFFFFFFFFFFn; i += 4; }
  while (i < n) { h = (rotl64((h ^ (BigInt(data[i])*P5)) * P1, 11n) * P1) & 0xFFFFFFFFFFFFFFFFn; i += 1; }
  h ^= h >> 33n; h = (h * P2) & 0xFFFFFFFFFFFFFFFFn; h ^= h >> 29n; h = (h * P3) & 0xFFFFFFFFFFFFFFFFn; h ^= h >> 32n;
  return h;
}

function radix_sort_u32(arr) {
  let a = Uint32Array.from(arr);
  for (const shift of [0, 8, 16, 24]) {
    const cnt = new Uint32Array(256);
    for (const x of a) cnt[(x >>> shift) & 0xFF]++;
    const pos = new Uint32Array(256);
    let s = 0; for (let i = 0; i < 256; i++) { pos[i] = s; s += cnt[i]; }
    const out = new Uint32Array(a.length);
    for (const x of a) { const b = (x >>> shift) & 0xFF; out[pos[b]++] = x; }
    a = out;
  }
  return a;
}

function aho_corasick(patterns, text) {
  const trie = [new Map()], fail = [0], out = [[]];
  for (const p of patterns) { let node = 0; for (const ch of p) { if (!trie[node].has(ch)) { trie[node].set(ch, trie.length); trie.push(new Map()); fail.push(0); out.push([]); } node = trie[node].get(ch); } out[node].push(p); }
  const q = []; for (const [ch, nx] of trie[0]) { fail[nx] = 0; q.push(nx); }
  while (q.length) { const s = q.shift(); for (const [ch, nx] of trie[s]) { q.push(nx); let f = fail[s]; while (f && !trie[f].has(ch)) f = fail[f]; fail[nx] = trie[f].get(ch) || 0; out[nx].push(...out[fail[nx]]); } }
  let node = 0, matches = 0; for (const ch of text) { while (node && !trie[node].has(ch)) node = fail[node]; node = trie[node].get(ch) || 0; matches += out[node].length; }
  return matches;
}

function chacha20_encrypt(nbytes) {
  const key = []; for (let i = 0; i < 8; i++) key.push((i * 0x01010101) >>> 0);
  const nonce = [0,0,0]; let nz = 0, counter = 0;
  for (let off = 0; off < nbytes; off += 64) {
    const c = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574];
    const s = [...c, ...key, counter, ...nonce];
    const w = s.slice();
    const qr = (aa,bb,cc,dd) => { w[aa]=(w[aa]+w[bb])>>>0; w[dd]^=w[aa]; w[dd]=((w[dd]<<16)|(w[dd]>>>16))>>>0; w[cc]=(w[cc]+w[dd])>>>0; w[bb]^=w[cc]; w[bb]=((w[bb]<<12)|(w[bb]>>>20))>>>0; w[aa]=(w[aa]+w[bb])>>>0; w[dd]^=w[aa]; w[dd]=((w[dd]<<8)|(w[dd]>>>24))>>>0; w[cc]=(w[cc]+w[dd])>>>0; w[bb]^=w[cc]; w[bb]=((w[bb]<<7)|(w[bb]>>>25))>>>0; };
    for (let r = 0; r < 10; r++) { qr(0,4,8,12); qr(1,5,9,13); qr(2,6,10,14); qr(3,7,11,15); qr(0,5,10,15); qr(1,6,11,12); qr(2,7,8,13); qr(3,4,9,14); }
    for (let i = 0; i < 16; i++) { const v = (w[i] + s[i]) >>> 0; if (v !== 0) nz++; }
    counter++;
  }
  return nz;
}

function lz4_roundtrip(data) {
  let out = 0, i = 0, n = data.length;
  const table = new Map();
  while (i < n) {
    let matched = false;
    if (i + 3 <= n) {
      const key = data[i].toString() + "," + data[i+1].toString() + "," + data[i+2].toString();
      if (table.has(key)) {
        const off = i - table.get(key);
        if (off >= 1 && off <= 255) {
          let l = 3;
          while (i + l < n && data[i+l] === data[i+l-off] && l < 255) l++;
          if (l >= 4) {
            out += 3;
            for (let j = 1; j < l; j++) {
              if (i + j + 3 <= n) table.set(data[i+j].toString() + "," + data[i+j+1].toString() + "," + data[i+j+2].toString(), i + j);
            }
            i += l;
            matched = true;
          }
        }
      }
      if (!matched) table.set(key, i);
    }
    if (!matched) { out += 2; i += 1; }
  }
  return out;
}

const BENCHMARK_INGEST = {
  xxhash64: () => { const b = Buffer.alloc(2 * 1024 * 1024); for (let i = 0; i < b.length; i++) b[i] = i & 0xFF; return xxhash64(b).toString(); },
  lz4: () => { const b = Buffer.alloc(4 * 1024 * 1024); for (let i = 0; i < b.length; i++) b[i] = i & 0xFF; return lz4_roundtrip(b); },
  chacha20: () => chacha20_encrypt(1024 * 1024),
  aho_corasick: () => aho_corasick(Array.from({length:1000},(_,i)=>"pat"+i), "x".repeat(1024 * 1024)),
  radix_sort_u32: () => radix_sort_u32(Array.from({length:100000},(_,i)=>(Math.imul(i, 2654435761) >>> 0))).reduce((a,b)=>a+b,0) % 1000000007,
};

const name = process.argv[2] || "radix_sort_u32";
console.log(BENCHMARK_INGEST[name]());
