# Lateralus Benchmark Entries

This file documents performance characteristics of stdlib algorithms and data structures.

---

## XOR Basis (GF(2) Linear Basis)

**Module:** `stdlib/xor_basis.ltl`

**Algorithm:** Maintains a basis of integers under XOR operation in GF(2) vector space.

**Operations:**
- `insert(basis, x)`: Add value x to basis
- `max_xor(basis)`: Find maximum XOR of any subset
- `can_form(basis, x)`: Check if x can be formed as XOR of basis elements
- `rank(basis)`: Return number of linearly independent vectors

**Complexity:**
- Time: O(log MAX_VAL) per operation, where MAX_VAL is the maximum value (typically 2^64)
- Space: O(log MAX_VAL) for the basis array (64 slots for 64-bit integers)

**Use Cases:**
- Finding maximum XOR subset
- Linear algebra over GF(2)
- Competitive programming problems involving XOR
- Cryptographic applications

**Benchmark Method:**
```bash
# Run the test suite (includes timing)
python -m lateralus_lang run tests/stdlib_spiral_wave_11.ltl

# For performance testing, create a benchmark with N insertions:
cat > /tmp/xor_bench.ltl << 'EOF'
let b = xor_basis_empty()
let mut i = 0
while i < 100000 {
    b = xor_basis_insert(b, i * 31337)
    i = i + 1
}
println(xor_basis_rank(b))
println(xor_basis_max_xor(b))
EOF
time python -m lateralus_lang run /tmp/xor_bench.ltl
```

**Expected Performance:**
- 100,000 insertions: ~0.5-2 seconds (interpreter), ~0.05-0.2 seconds (C backend)
- Each insertion: O(64) worst case (64-bit integers)
- Memory: 64 integers per basis (~512 bytes)

**Reference Implementation:**
The algorithm is based on Gaussian elimination over GF(2). For each insertion, we reduce the value by XORing with existing basis elements until we find an empty slot or determine linear dependence.

---

## Adding New Entries

When adding a new stdlib module with performance-critical operations:

1. Add a section above with:
   - Module name and file path
   - Algorithm description
   - Time and space complexity
   - Benchmark method (reproducible command)
   - Expected performance numbers

2. Include pinned test vectors in the corresponding `tests/stdlib_spiral_wave_N.ltl` file

3. Update this file with a PR referencing the module
