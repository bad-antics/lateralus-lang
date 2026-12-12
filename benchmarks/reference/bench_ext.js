/**
 * Node.js reference implementations for extended benchmarks.
 */
const crypto = require('crypto');
const { xxhash64 } = require('xxhashjs');
const lz4 = require('lz4-node').default || require('lz4-node');

function benchmarkXxhash64(dataSizeMb = 2) {
  const data = crypto.randomBytes(dataSizeMb * 1024 * 1024);
  const t0 = process.hrtime.bigint();
  const hash = xxhash64(data);
  const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
  return { elapsed, hash: hash.toString() };
}

function benchmarkLz4Roundtrip(dataSizeMb = 4) {
  const data = crypto.randomBytes(dataSizeMb * 1024 * 1024);
  const t0 = process.hrtime.bigint();
  const compressed = lz4.compress(data);
  const decompressed = lz4.decompress(compressed);
  const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
  if (!data.equals(decompressed)) throw new Error('LZ4 round-trip failed');
  return { elapsed, compressedSize: compressed.length };
}

function benchmarkChaCha20Encrypt(dataSizeMb = 1) {
  const data = crypto.randomBytes(dataSizeMb * 1024 * 1024);
  const key = crypto.randomBytes(32);
  const iv = crypto.randomBytes(16);
  const cipher = crypto.createCipheriv('chacha20-pol y1305', key, iv);
  const t0 = process.hrtime.bigint();
  const encrypted = Buffer.concat([cipher.update(data), cipher.final()]);
  const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
  return { elapsed, encryptedSize: encrypted.length };
}

function radixSortU32(arr) {
  if (!arr || arr.length === 0) return arr;
  
  const n = arr.length;
  const result = arr.slice();
  const maxVal = Math.max(...arr);
  let exp = 1;
  
  while (Math.floor(maxVal / exp) > 0) {
    const count = new Array(10).fill(0);
    for (let i = 0; i < n; i++) {
      count[Math.floor(result[i] / exp) % 10]++;
    }
    
    for (let i = 1; i < 10; i++) {
      count[i] += count[i - 1];
    }
    
    const output = new Array(n);
    for (let i = n - 1; i >= 0; i--) {
      output[count[Math.floor(result[i] / exp) % 10] - 1] = result[i];
      count[Math.floor(result[i] / exp) % 10]--;
    }
    
    result.splice(0, n, ...output);
    exp *= 10;
  }
  
  return result;
}

function benchmarkRadixSortU32(keysCount = 100000) {
  const keys = Array.from({ length: keysCount }, () => 
    Math.floor(Math.random() * 4294967296)
  );
  
  const t0 = process.hrtime.bigint();
  const sorted = radixSortU32(keys);
  const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
  
  // Verify
  const expected = keys.slice().sort((a, b) => a - b);
  if (JSON.stringify(sorted) !== JSON.stringify(expected)) {
    throw new Error('Radix sort failed');
  }
  
  return { elapsed, count: sorted.length };
}

module.exports = {
  benchmarkXxhash64,
  benchmarkLz4Roundtrip,
  benchmarkChaCha20Encrypt,
  benchmarkRadixSortU32,
};

if (require.main === module) {
  console.log('Running extended benchmarks (Node.js)...');
  console.log();
  
  console.log('1. xxhash64 over 2 MB:');
  let result = benchmarkXxhash64();
  console.log(`   Time: ${result.elapsed.toFixed(4)}s, Hash: ${result.hash}`);
  console.log();
  
  console.log('2. lz4 compress + decompress (4 MB):');
  result = benchmarkLz4Roundtrip();
  console.log(`   Time: ${result.elapsed.toFixed(4)}s, Compressed size: ${result.compressedSize} bytes`);
  console.log();
  
  console.log('3. chacha20 encrypt (1 MB):');
  result = benchmarkChaCha20Encrypt();
  console.log(`   Time: ${result.elapsed.toFixed(4)}s, Encrypted size: ${result.encryptedSize} bytes`);
  console.log();
  
  console.log('4. radix_sort_u32 (100,000 keys):');
  result = benchmarkRadixSortU32();
  console.log(`   Time: ${result.elapsed.toFixed(4)}s, Keys sorted: ${result.count}`);
}
