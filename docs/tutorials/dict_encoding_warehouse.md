# Tutorial: Dictionary Encoding and Index Bit Width in Warehouse Scanners

In high-performance warehouse management systems, scanning inventory tags efficiently is critical. **Dictionary encoding** allows variable-length string labels (e.g., `["bin_a", "bin_b", "bin_c"]`) to be compressed into compact integer indices referencing a shared dictionary or lookup table.

This tutorial explores **`index_bit_width`**—the number of bits required to store each index—focusing specifically on the boundary condition where inventory grows from **four bins to five bins**.

---

## 1. The Packed Bit Budget

When storing a sequence of warehouse bin references, packing indices into the minimum number of bits maximizes memory cache efficiency and reduces bandwidth over scanner communication links. 

The bit width required to represent $N$ unique dictionary entries is given by:

$$\text{index\_bit\_width} = \lceil \log_2(N) \rceil$$

Let's examine how this behaves across different warehouse inventory sizes:

| Number of Bins ($N$) | Calculation ($\log_2 N$) | $\lceil \log_2 N \rceil$ | Max Addressable Values |
| :--- | :--- | :--- | :--- |
| **0** (Empty) | $\log_2(0)$ (Undefined/Edge) | **0 bits** | 0 |
| **1** (Single label) | $\log_2(1) = 0$ | **0 bits** *(or 1 optimized)* | 1 |
| **2** bins | $\log_2(2) = 1$ | **1 bit** | 2 |
| **3** bins | $\log_2(3) \approx 1.58$ | **2 bits** | 4 |
| **4** bins | $\log_2(4) = 2$ | **2 bits** | 4 |
| **5** bins | $\log_2(5) \approx 2.32$ | **3 bits** | 8 |

---

## 2. Why the 4-to-5 Boundary Changes Index Width

At **4 bins** (`00`, `01`, `10`, `11`), a **2-bit** integer can uniquely identify every bin:
* `00` $\rightarrow$ Bin A
* `01` $\rightarrow$ Bin B
* `10` $\rightarrow$ Bin C
* `11` $\rightarrow$ Bin D

When a **5th bin** (`Bin E`) is added to the warehouse:
* Four bit patterns (`000` through `011`) are no longer sufficient because we need to address 5 distinct entities.
* A 2-bit field can only represent $2^2 = 4$ states.
* Therefore, the encoding width **automatically expands from 2 bits to 3 bits** (`$\lceil \log_2(5) \rceil = 3$`). 
* With 3 bits, values range from `000` to `100` (supporting up to 8 bins before the next width transition at 9 bins).

---

## 3. Edge Cases: Empty and Single-Label Warehouses

* **Empty Warehouse ($N = 0$):** Requires 0 bits per index, as no items exist to reference. Serializers emit an empty bitstream with a dictionary header count of zero.
* **Single-Label Warehouse ($N = 1$):** Mathematically $\log_2(1) = 0$ bits. In practical pipelines, encoders may allocate 0 bits (omitting index bits entirely since every item points to index `0`) or 1 bit depending on the strictness of the fixed-width bitpacker.

---

## 4. Example Verification Code

Below is a verified output check demonstrating the bit-width calculation for our warehouse scanner:

```lateralus
fn test_warehouse_bit_width() {
    assert(index_bit_width(0) == 0);
    assert(index_bit_width(1) == 0);
    assert(index_bit_width(4) == 2);
    assert(index_bit_width(5) == 3); // Crossing the 4-to-5 boundary!
}
```