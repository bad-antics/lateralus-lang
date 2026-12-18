# Native Luhn Batch Validator

An original numeric Luhn validator, with a small Python reference and a native
Lateralus port. The workload uses synthetic identifiers only. A valid checksum
detects some typing mistakes; it does not establish that an account exists.

## Scope

- Integer identifiers from 0 through 9,999,999,999,999, inclusive.
- Leading zeroes are not preserved by the numeric interface.
- Negative and out-of-range identifiers are rejected.
- Appended check digits are generated for nonnegative payloads up to 999,999,999,999.
- The interpreter's explicit integer conversion after division is exact in this
  bounded range. This example does not claim support for all 64-bit identifiers.

The Python reference is `examples/luhn_batch.py`; the port is
`examples/luhn_batch.ltl`. No compiler or generated-C patches are required.

## Run

From the repository root, using Python 3.10+:

```sh
python examples/luhn_batch.py
python -m lateralus_lang c examples/luhn_batch.ltl -o luhn_batch.c
cc -O2 -std=c99 luhn_batch.c -o luhn_batch
./luhn_batch
```

On Windows, choose `luhn_batch.exe` as the output executable. With the optional
`ziglang` Python package installed, `python -m ziglang cc` can replace `cc`.
Generated C and executables are build artifacts and are not committed.
Set `PYTHONUTF8=1` on Windows when using the CLI and running the repository suite.

## Validation

```sh
python -m unittest discover -s tests -p test_luhn_batch.py -v
```

The tests use a separate, left-to-right string algorithm as an oracle rather
than copying the port's numeric loop. They check all 10,000 integers below
10,000, 2,000 seeded longer values, pinned vectors, and every single-digit
replacement in 240 generated identifiers. An additional native/interpreter
comparison covers 10,105 inputs including bounds and invalid inputs. Native
tests require a C99 compiler; `LUHN_CC` selects a command explicitly.

Pinned vectors include `18` and `1230` as valid, `19` and `1231` as invalid,
and `79927398713` as valid versus `79927398714` as invalid. Zero is valid
under this numeric interface; an empty string is not part of the interface.

## Reproduce the Benchmark

```sh
python benchmarks/benchmark_luhn.py
```

Both programs generate the same 300,000 identifiers, compute their check digits,
validate them, and reject 300,000 variants with changed final digits. Every timed
run must produce byte-identical output. The harness compiles once outside the
timed region, performs two warmups per program, then alternates execution order
for nine measurements. Whole-process timing includes process startup and stdout
for both implementations. It does not time compiler startup against Python.

Raw samples, versions, compiler flags, output, and medians are recorded in
`benchmarks/results/luhn_batch_results.json`. The captured Windows measurement
has a Python median of 1.0564643 seconds and a native median of 0.0224168 seconds,
about 47.13 times faster on that machine. This is a measured example workload,
not a claim about other machines or the language generally. Rerunning the harness
overwrites the result with the new measurements and fails qualification if the
native median is not lower.

The full repository suite was also run on Windows with `PYTHONUTF8=1`:
2,062 passed, 3 skipped, and 2 failed. Both failures are in the existing FFI
tests (`test_ffi_alloc_free` and `test_ffi_write_read_string`), which try to load
`libc.so.6` on Windows. The five added example tests passed. No compiler, FFI,
or other runtime source is changed by this contribution.

The pinned batch summary is:

```text
count:300000
accepted:300000
rejected:300000
checksum:149968470755
state:2606011018
```
