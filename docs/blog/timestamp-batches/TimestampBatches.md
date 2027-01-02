# Did the sensor report twice? Keeping timestamp counts in Lateralus

A sensor sends a batch every minute. A quiet minute produces an empty batch. Two events in the same clock tick produce two identical timestamps. Losing that distinction changes the event count even when every timestamp you display looks plausible.

Let's use [frame_of_reference.ltl](https://github.com/bad-antics/lateralus-lang/blob/main/stdlib/frame_of_reference.ltl) to store a batch and recover it. We'll keep one extra integer per batch, the number of samples.

## Start with a clock that runs late

Take timestamps in milliseconds. The fourth reading arrives three milliseconds late, and the fifth is back on schedule.

| Reading | Gap | Change in gap |
|---:|---:|---:|
| 100 | - | - |
| 110 | 10 | - |
| 120 | 10 | 0 |
| 133 | 13 | +3 |
| 140 | 7 | -6 |

Our pinned vector for `encode_dod([100, 110, 120, 133, 140])` is `first = 100`, `second_delta = 10`, `dods = [0, 3, -6]`. The last entry is easy to get wrong. The gap drops from 13 to 7, so the change is -6. To decode, add -6 to the previous gap, then add 7 to 133.

Check those three fields independently. A round trip alone can hide a mistake shared by the encoder and decoder.

## Find the missing information

Try these inputs against the linked implementation. Each row has the same encoded fields.

| Input | first | second_delta | dods | Raw decode_dod result |
|---|---:|---:|---|---|
| [] | 0 | 0 | [] | [0] |
| [0] | 0 | 0 | [] | [0] |
| [0, 0] | 0 | 0 | [] | [0] |

The decoder seeds its output with the first reading. When both the initial gap and the number of gap changes are zero, it returns that one reading. No decoder can infer which of these three batches arrived from those fields alone.

Record `len(xs)` in the batch header **before** discarding the input. Pass that saved count alongside the packet at read time. If your container already records a row count for this exact batch, reuse it. A count for an entire file won't distinguish individual batches.

## Run the example

Tested with the Python reference interpreter and standard library shipped in [Lateralus 3.2.0](https://pypi.org/project/lateralus-lang/3.2.0/). From the unpacked example directory, download the official wheel and run it directly with Python 3. No global installation is needed.

```sh
python -m pip download --only-binary=:all: --no-deps lateralus-lang==3.2.0
python run.py lateralus_lang-3.2.0-py3-none-any.whl
```

The runner checks the wheel digest, combines the module with the example in a temporary source file and requires one PASS wire fields line followed by eight PASS batch lines. To compare with a local checkout, run `python run.py /path/to/lateralus-lang`. A newer decoder may handle some edge cases differently.

```text
fn restore_batch(n: int, packet: map) -> list {
    if n == 0 { return [] }
    if n == 2 && packet["second_delta"] == 0 {
        return [packet["first"], packet["first"]]
    }
    return decode_dod(packet)
}

fn same_samples(a: list, b: list) -> bool {
    if len(a) != len(b) { return false }
    let j = 0
    while j < len(a) {
        if a[j] != b[j] { return false }
        j = j + 1
    }
    return true
}

fn check_batch(xs: list) {
    let packet = encode_dod(xs)
    let restored = restore_batch(len(xs), packet)
    if same_samples(xs, restored) {
        print("PASS batch")
    } else {
        print("FAIL batch")
    }
}

fn main() {
    let p = encode_dod([100, 110, 120, 133, 140])
    if p["first"] == 100 && p["second_delta"] == 10 && same_samples(p["dods"], [0, 3, -6]) {
        print("PASS wire fields")
    } else {
        print("FAIL wire fields")
    }
    check_batch([])
    check_batch([0])
    check_batch([0, 0])
    check_batch([42])
    check_batch([42, 42])
    check_batch([10, 15])
    check_batch([10, 10, 14])
    check_batch([100, 110, 120, 133, 140])
}

main()
```

## Why the two guards are narrow

An empty batch needs no seed. A pair with zero gap needs two copies of its first value. For a longer batch such as `[10, 10, 14]`, the initial gap is also zero, but the next gap change is 4. Returning early for every zero gap would drop the last reading. That is why the pair guard checks the count as well.

Try removing the pair guard. With the decoder described above, the third and fifth batch checks should fail. Restore it and change the expected -6 to -3. Only the field check should fail.

This wrapper assumes a trusted count paired with its own encoded batch. For stored data, validate the header and the decoded length before consuming the result. If the original count was never saved, flag ambiguous historical batches for review.
