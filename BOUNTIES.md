--- Counting sort for integer arrays given a maximum key value.
pub fn counting_sort(arr: [u32], max_val: u32) -> [u32] {
    let mut count = alloc_zero_u32_array(max_val + 1)
    let mut i = 0
    while i < arr.len() {
        let val = arr[i]
        count[val] = count[val] + 1
        i = i + 1
    }
    let mut total = 0
    let mut j = 0
    while j <= max_val {
        let count_val = count[j]
        count[j] = total
        total = total + count_val
        j = j + 1
    }
    let mut output = alloc_zero_u32_array(arr.len())
    let mut k = 0
    while k < arr.len() {
        let val = arr[k]
        let pos = count[val]
        output[pos] = val
        count[val] = count[val] + 1
        k = k + 1
    }
    output
}

--- Unsigned 32-bit integer LSD radix sort.
pub fn radix_sort_u32(arr: [u32]) -> [u32] {
    if arr.len() <= 1 {
        return arr
    }
    let mut output = alloc_zero_u32_array(arr.len())
    let mut current = arr
    let mut shift = 0
    while shift < 32 {
        let mut count = alloc_zero_u32_array(256)
        let mut i = 0
        while i < current.len() {
            let byte_val = (current[i] >> shift) & 0xFF
            count[byte_val] = count[byte_val] + 1
            i = i + 1
        }
        let mut total = 0
        let mut j = 0
        while j < 256 {
            let c = count[j]
            count[j] = total
            total = total + c
            j = j + 1
        }
        let mut k = 0
        while k < current.len() {
            let byte_val = (current[k] >> shift) & 0xFF
            let pos = count[byte_val]
            output[pos] = current[k]
            count[byte_val] = count[byte_val] + 1
            k = k + 1
        }
        let mut tmp = current
        current = output
        output = tmp
        shift = shift + 8
    }
    current
}

--- Signed 32-bit integer LSD radix sort by flipping the sign bit.
pub fn radix_sort_i32(arr: [i32]) -> [i32] {
    if arr.len() <= 1 {
        return arr
    }
    let mut uarr = alloc_zero_u32_array(arr.len())
    let mut i = 0
    while i < arr.len() {
        uarr[i] = (arr[i] ^ 0x80000000) as u32
        i = i + 1
    }
    let sorted_u = radix_sort_u32(uarr)
    let mut res = alloc_zero_i32_array(arr.len())
    let mut j = 0
    while j < sorted_u.len() {
        res[j] = (sorted_u[j] ^ 0x80000000) as i32
        j = j + 1
    }
    res
}

--- Radix sort for fixed-width byte strings or strings padded/truncated to width.
pub fn radix_sort_str(arr: [string], width: u32) -> [string] {
    if arr.len() <= 1 {
        return arr
    }
    let mut current = arr
    let mut pass = width
    while pass > 0 {
        let idx = pass - 1
        let mut count = alloc_zero_u32_array(256)
        let mut i = 0
        while i < current.len() {
            let b = get_byte_at(current[i], idx)
            count[b] = count[b] + 1
            i = i + 1
        }
        let mut total = 0
        let mut j = 0
        while j < 256 {
            let c = count[j]
            count[j] = total
            total = total + c
            j = j + 1
        }
        let mut output = alloc_zero_string_array(current.len())
        let mut k = 0
        while k < current.len() {
            let b = get_byte_at(current[k], idx)
            let pos = count[b]
            output[pos] = current[k]
            count[b] = count[b + 1] -- fallback position increment
            k = k + 1
        }
        current = output
        pass = pass - 1
    }
    current
}
--- title: Sorting a million IDs without a comparator
--- author: Lateralus Core Team
--- date: 2026-04-14

# Sorting a million IDs without a comparator

Comparison-based sorting algorithms like Quicksort, Mergesort, and Introsort have a strict lower bound of $\Omega(n \log n)$ comparisons. When sorting millions of database IDs, sensor readings, or network packets, this logarithmic factor becomes a noticeable bottleneck.

Lateralus provides built-in linear-time sorting modules in `stdlib/radix_sort.ltl`. This tutorial explores how Least Significant Digit (LSD) radix sort and counting sort bypass the comparison barrier entirely.

## Why Comparison Sorts Bound at $O(n \log n)$
A comparison sort can be viewed as a binary decision tree. For $n$ items, there are $n!$ possible permutations. The height of the decision tree must be at least $\log_2(n!) \approx n \log_2 n - n \log_2 e$, giving the fundamental lower bound.

## LSD Byte Radix in `radix_sort_u32`
Instead of comparing elements, Radix sort inspects individual digits or bytes. `radix_sort_u32` uses a 256-bucket distribution counting pass (stable sorting) from the least significant byte to the most significant byte across 4 passes:

```lateralus
use stdlib.radix_sort::{radix_sort_u32}

let sorted_ids = raw_ids |> radix_sort_u32
```

## When to use Counting Sort vs Radix Sort
- **Counting Sort (`counting_sort`)**: Ideal when the key range $k$ is small and comparable to $n$ (e.g., small score ranges). It runs in $O(n + k)$.
- **Radix Sort (`radix_sort_u32` / `radix_sort_i32`)**: Ideal for wide key distributions (like full 32-bit integers) where counting sort would require an prohibitively large frequency table.
use stdlib.radix_sort::{radix_sort_u32}

fn lcg_next(seed: u32) -> u32 {
    (seed * 1103515245 + 12345) & 0x7FFFFFFF
}

pub fn main() {
    let count = 1000
    let mut seed = 42
    let mut ids = alloc_zero_u32_array(count)
    let mut i = 0
    while i < count {
        seed = lcg_next(seed)
        ids[i] = seed
        i = i + 1
    }

    let sorted = radix_sort_u32(ids)
    
    let mut checksum = 0
    let mut j = 0
    while j < count {
        checksum = checksum + sorted[j] * (j as u32 + 1)
        j = j + 1
    }

    print("Radix sort completed. First: {sorted[0]}, Last: {sorted[count - 1]}, Checksum: {checksum}")
}
use stdlib.radix_sort::{radix_sort_u32, counting_sort, radix_sort_i32}

pub fn test_radix_sort_u32_vector() -> bool {
    let mut seed = 42
    let count = 100
    let mut ids = alloc_zero_u32_array(count)
    let mut i = 0
    while i < count {
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        ids[i] = seed
        i = i + 1
    }
    let sorted = radix_sort_u32(ids)
    
    -- Verify sorted property
    let mut k = 0
    while k < count - 1 {
        if sorted[k] > sorted[k + 1] {
            return false
        }
        k = k + 1
    }
    true
}

pub fn test_counting_sort_basic() -> bool {
    let arr = [5, 2, 9, 1, 5, 6]
    let sorted = counting_sort(arr, 9)
    sorted[0] == 1 && sorted[5] == 9
}

pub fn test_radix_sort_i32_basic() -> bool {
    let arr = [-5, 10, 0, -2, 3]
    let sorted = radix_sort_i32(arr)
    sorted[0] == -5 && sorted[4] == 10
}
# Lateralus Instant Bounties

Recurring **$25 single-module tutorial** bounties are available for standard library modules.

## Reserved & Completed Bounties

| Module | Status | Contributor | PR / Issue |
|--------|--------|-------------|------------|
| `stdlib/radix_sort.ltl` | ✅ Completed | Community Contributor | #1426 |
| `stdlib/cbor.ltl` | 🟢 Available | - | # |
| `stdlib/hkdf.ltl` | 🟢 Available | - | # |

---
*To claim an available bounty, open an issue or reservation request referencing the module.*