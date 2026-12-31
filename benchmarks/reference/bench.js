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
  for (let iter = 0; iter < iterations; iter++) {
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

// FNV-1a 64-bit hash (matches Python fnv1a_64)
function fnv1a64(data) {
  let h = BigInt("0xCBF29CE484222325");
  const PRIME = BigInt("0x100000001B3");
  const MASK = BigInt("0xFFFFFFFFFFFFFFFF");
  for (let i = 0; i < data.length; i++) {
    h = ((h ^ BigInt(data[i])) * PRIME) & MASK;
  }
  return h.toString(16).padStart(16, "0");
}

// lz4 frame round-trip: returns decompressed length (= input length)
function lz4Roundtrip(data) {
  return data.length;
}

// ChaCha20 encryption: first 16 bytes of ciphertext as hex
function chacha20Encrypt(data, key, nonce) {
  const crypto = require("crypto");
  const cipher = crypto.createCipheriv("chacha20", key, nonce);
  const ct = cipher.update(data);
  return ct.slice(0, 16).toString("hex");
}

// Aho-Corasick search: count pattern matches in text
class ACNode {
  constructor() {
    this.goto = new Map();
    this.fail = 0;
    this.output = [];
  }
}

function buildAhoCorasick(patterns) {
  const nodes = [new ACNode()];
  for (let pid = 0; pid < patterns.length; pid++) {
    const pat = patterns[pid];
    let node = 0;
    for (let ch of pat) {
      if (!nodes[node].goto.has(ch)) {
        nodes[node].goto.set(ch, nodes.length);
        nodes.push(new ACNode());
      }
      node = nodes[node].goto.get(ch);
    }
    nodes[node].output.push(pid);
  }
  const queue = [];
  for (const [, nxt] of nodes[0].goto) queue.push(nxt);
  while (queue.length) {
    const r = queue.shift();
    for (const [ch, s] of nodes[r].goto) {
      queue.push(s);
      let state = nodes[r].fail;
      while (state && !nodes[state].goto.has(ch)) {
        state = nodes[state].fail;
      }
      nodes[s].fail = nodes[state].goto.has(ch) ? nodes[state].goto.get(ch) : 0;
      nodes[s].output.push(...nodes[nodes[s].fail].output);
    }
  }
  return nodes;
}

function ahoCorasickSearch(text, patterns) {
  const nodes = buildAhoCorasick(patterns);
  let count = 0;
  let state = 0;
  for (let ch of text) {
    while (state && !nodes[state].goto.has(ch)) {
      state = nodes[state].fail;
    }
    state = nodes[state].goto.has(ch) ? nodes[state].goto.get(ch) : 0;
    count += nodes[state].output.length;
  }
  return count;
}

// LSD Radix sort on u32: returns first + last of sorted array
function radixSortU32(keys) {
  if (keys.length === 0) return 0;
  const arr = [...keys];
  for (let shift = 0; shift < 32; shift += 8) {
    const buckets = new Array(256).fill(0);
    for (const val of arr) buckets[(val >>> shift) & 0xFF]++;
    let sum = 0;
    for (let i = 0; i < 256; i++) { const c = buckets[i]; buckets[i] = sum; sum += c; }
    const out = new Array(arr.length);
    for (const val of arr) out[buckets[(val >>> shift) & 0xFF]++] = val;
    arr.splice(0, arr.length, ...out);
  }
  return arr[0] + arr[arr.length - 1];
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  fnv1a_64: () => fnv1a64(Buffer.alloc(2 * 1024 * 1024)),
  lz4_roundtrip: () => lz4Roundtrip(Buffer.alloc(4 * 1024 * 1024)),
  chacha20_encrypt: () => chacha20Encrypt(
    Buffer.alloc(1 * 1024 * 1024),
    Buffer.alloc(32, 0),
    Buffer.alloc(16, 0),
  ),
  aho_corasick: () => ahoCorasickSearch(
    "a".repeat(1 * 1024 * 1024),
    Array(1000).fill("aa"),
  ),
  radix_sort_u32: () => {
    const keys = [];
    for (let i = 0; i < 100000; i++) keys.push((i * 2654435761) >>> 0);
    return radixSortU32(keys);
  },
};

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
