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

function feeRoundingAudit() {
  const numPayments = 100000;
  const batchSize = 100;
  const numBatches = numPayments / batchSize;
  
  // Generate payments using PRNG
  let s = 17;
  const payments = [];
  for (let i = 0; i < numPayments; i++) {
    s = (48271 * s) % 2147483647;
    let amt = 1 + s % 99999;
    if ((i + 1) % 7 === 0) {
      amt = -amt;
    }
    payments.push(amt);
  }
  
  // Audit each batch
  let pos = 0, neg = 0, zero = 0;
  let net = 0, absDrift = 0;
  let maxAbs = 0, maxAbsBatch = 0;
  
  for (let b = 0; b < numBatches; b++) {
    const start = b * batchSize;
    const end = start + batchSize;
    
    // Per-payment fees
    let perPaymentFee = 0;
    for (let j = start; j < end; j++) {
      const a = Math.abs(payments[j]);
      let fee = Math.floor((a * 29 + 500) / 1000);
      if (payments[j] < 0) {
        fee = -fee;
      }
      perPaymentFee += fee;
    }
    
    // Batch fee
    let batchSum = 0;
    for (let k = start; k < end; k++) {
      batchSum += payments[k];
    }
    const a = Math.abs(batchSum);
    let batchFee = Math.floor((a * 29 + 500) / 1000);
    if (batchSum < 0) {
      batchFee = -batchFee;
    }
    
    const delta = perPaymentFee - batchFee;
    if (delta > 0) {
      pos++;
    } else if (delta < 0) {
      neg++;
    } else {
      zero++;
    }
    net += delta;
    absDrift += Math.abs(delta);
    if (Math.abs(delta) > maxAbs) {
      maxAbs = Math.abs(delta);
      maxAbsBatch = b + 1;
    }
  }
  
  return `positive: ${pos}, negative: ${neg}, zero: ${zero}, net: ${net}, abs_drift: ${absDrift}, max_abs: ${maxAbs} in batch ${maxAbsBatch}`;
}

const benchmarks = {
  fib: () => fib(32),
  sieve: () => sieve(50000),
  mandelbrot: () => mandelbrot(150, 100, 255),
  nbody: () => nbody(5, 5000),
  binary_trees: () => checkTree(makeTree(12)),
  fee_rounding: () => feeRoundingAudit(),
};

const name = process.argv[2] || "fib";
console.log(benchmarks[name]());
