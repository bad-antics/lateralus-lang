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

// ── stdlib set ───────────────────────────────────────────────────────────
const M64 = (1n << 64n) - 1n;
const P1 = 0x9e3779b185ebca87n;
const P2 = 0xc2b2ae3d27d4eb4fn;
const P3 = 0x165667b19e3779f9n;
const P4 = 0x85ebca77c2b2ae63n;
const P5 = 0x27d4eb2f165667c5n;

const rotl64 = (x, r) => ((x << BigInt(r)) | (x >> BigInt(64 - r))) & M64;
const xxhRound = (acc, val) => rotl64((acc + val * P2) & M64, 31) * P1 & M64;

function xxh64(buf, seed = 0n) {
  const n = buf.length;
  let i = 0;
  let h;
  if (n >= 32) {
    let v1 = (seed + P1 + P2) & M64;
    let v2 = (seed + P2) & M64;
    let v3 = seed & M64;
    let v4 = (seed - P1) & M64;
    while (i + 32 <= n) {
      v1 = xxhRound(v1, buf.readBigUInt64LE(i));
      v2 = xxhRound(v2, buf.readBigUInt64LE(i + 8));
      v3 = xxhRound(v3, buf.readBigUInt64LE(i + 16));
      v4 = xxhRound(v4, buf.readBigUInt64LE(i + 24));
      i += 32;
    }
    h = (rotl64(v1, 1) + rotl64(v2, 7) + rotl64(v3, 12) + rotl64(v4, 18)) & M64;
    for (const v of [v1, v2, v3, v4]) h = ((h ^ xxhRound(0n, v)) * P1 + P4) & M64;
  } else {
    h = (seed + P5) & M64;
  }
  h = (h + BigInt(n)) & M64;
  while (i + 8 <= n) {
    h ^= xxhRound(0n, buf.readBigUInt64LE(i));
    h = (rotl64(h, 27) * P1 + P4) & M64;
    i += 8;
  }
  if (i + 4 <= n) {
    h ^= (BigInt(buf.readUInt32LE(i)) * P1) & M64;
    h = (rotl64(h, 23) * P2 + P3) & M64;
    i += 4;
  }
  while (i < n) {
    h ^= (BigInt(buf[i]) * P5) & M64;
    h = rotl64(h, 11) * P1 & M64;
    i += 1;
  }
  h ^= h >> 33n;
  h = (h * P2) & M64;
  h ^= h >> 29n;
  h = (h * P3) & M64;
  h ^= h >> 32n;
  return h;
}

const rotl32 = (x, r) => ((x << r) | (x >>> (32 - r))) >>> 0;

function chachaBlock(key, nonce, counter) {
  const qr = (x, a, b, c, d) => {
    x[a] = (x[a] + x[b]) >>> 0;
    x[d] = rotl32(x[d] ^ x[a], 16);
    x[c] = (x[c] + x[d]) >>> 0;
    x[b] = rotl32(x[b] ^ x[c], 12);
    x[a] = (x[a] + x[b]) >>> 0;
    x[d] = rotl32(x[d] ^ x[a], 8);
    x[c] = (x[c] + x[d]) >>> 0;
    x[b] = rotl32(x[b] ^ x[c], 7);
  };
  const st = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574];
  for (let i = 0; i < 32; i += 4) st.push(key.readUInt32LE(i));
  st.push(counter >>> 0);
  for (let i = 0; i < 12; i += 4) st.push(nonce.readUInt32LE(i));
  const w = st.slice();
  for (let r = 0; r < 10; r++) {
    qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15);
    qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14);
  }
  const out = Buffer.alloc(64);
  for (let i = 0; i < 16; i++) out.writeUInt32LE((w[i] + st[i]) >>> 0, i * 4);
  return out;
}

function chachaXor(key, nonce, counter, data) {
  const out = Buffer.alloc(data.length);
  for (let off = 0, c = counter; off < data.length; off += 64, c++) {
    const ks = chachaBlock(key, nonce, c);
    const end = Math.min(off + 64, data.length);
    for (let i = off; i < end; i++) out[i] = data[i] ^ ks[i - off];
  }
  return out;
}

const blockOf = (size, step) => Buffer.from(Array.from({ length: size }, (_, i) => (i * step) % 256));
const repeatTo = (block, want) => Buffer.from(block.toString("latin1").repeat(Math.ceil(want / block.length)).slice(0, want), "latin1");

function stdlibSet() {
  const buf = repeatTo(blockOf(65536, 7), 2097152);
  console.log(xxh64(buf, 0n).toString());

  const data = repeatTo(blockOf(65536, 3), 4194304);
  const sum = data.reduce((a, b) => a + b, 0);
  console.log(`${data.length}:${data.length}:${sum % 1000003}`);

  const cipher = chachaXor(blockOf(32, 11), blockOf(12, 5), 1, repeatTo(blockOf(65536, 13), 1048576));
  const csum = cipher.reduce((a, b) => a + b, 0);
  const head = cipher.subarray(0, 8).reduce((a, b) => a + b, 0);
  console.log(`${csum % 1000003}:${head}`);

  const patterns = Array.from({ length: 1000 }, (_, i) => `pat${i}tern`);
  const text = "zebra pat17tern quokka pat999tern gnu ".repeat(32768);
  let hits = 0;
  for (const p of patterns) {
    let at = 0;
    while ((at = text.indexOf(p, at)) !== -1) {
      hits += 1;
      at += 1;
    }
  }
  console.log(hits);

  const keys = [];
  let x = 12345;
  for (let i = 0; i < 100000; i++) {
    x = (Math.imul(x, 1103515245) + 12345) % 4294967296;
    if (x < 0) x += 4294967296;
    keys.push(x);
  }
  const ordered = keys.slice().sort((a, b) => a - b);
  console.log(`${ordered[0]}:${ordered[50000]}:${ordered[99999]}`);
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  stdlib: () => stdlibSet(),
};

const name = process.argv[2] || "fib";
const result = benchmarks[name]();
if (result !== undefined) console.log(result);
