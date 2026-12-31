# Run-Length Encoding and Optimal Image Scan Orders

Run-Length Encoding (RLE) is one of the simplest and most effective lossless compression techniques for data with runs of identical consecutive values. In this tutorial, we explore how RLE works in **Lateralus**, how to implement it cleanly using our pipeline operators (`|>`), and how the choice of **image scan order** dramatically impacts compression efficiency for 2D raster data.

---

## 1. What is Run-Length Encoding?

Consider a 1D sequence of pixels or bytes:
```
[5, 5, 5, 5, 2, 2, 9, 9, 9, 9, 9, 9, 9]
```
Instead of storing all 13 values, RLE compresses this into pairs of `(count, value)`:
```
[(4, 5), (2, 2), (7, 9)]
```
If values repeat frequently, the encoded representation is significantly smaller than the raw input.

### RLE in Lateralus

In Lateralus, we can implement an RLE compressor concisely using pattern matching and higher-order pipeline combinators:

```lateralus
--- Compresses a slice of bytes into (count, byte) runs.
fn encode_rle(data: &[U8]) -> List<(U8, U8)> {
    match data {
        [] => [],
        [x, ...rest] => {
            let run_len = 1 + rest.take_while(|&v| v == *x).len();
            let encoded_pair = (run_len as U8, *x);
            [encoded_pair] + encode_rle(data[run_len..])
        }
    }
}
```

---

## 2. The 2D Challenge: Image Scan Order

When dealing with 2D images (grids of pixels with width $W$ and height $H$), a 1D compression algorithm like RLE requires flattening the 2D grid into a 1D stream. **The order in which you traverse (scan) the pixels determines how many consecutive runs are formed**, directly dictating the compression ratio.

Let us consider three common scan strategies:
1. **Row-Major (Raster Scan)**: Standard left-to-right, top-to-bottom.
2. **Column-Major**: Top-to-bottom, left-to-right.
3. **Z-Order Curve (Morton Order)**: Recursive quadtree traversal preserving spatial locality.

### Visualizing Scan Impact

Suppose we have a simple $4 \times 4$ image where a dark object sits in the upper-left quadrant:

```
0 0 1 1
0 0 1 1
2 2 2 2
2 2 2 2
```

* **Row-Major Scan**: `[0, 0, 1, 1, 0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2]`
  * *Runs*: `(2, 0), (2, 1), (2, 0), (2, 1), (8, 2)` — **5 runs**.
* **Z-Order Scan**: Visits spatial clusters together, grouping top-left quadrant `[0, 0, 0, 0]` into a single contiguous block.
  * *Runs*: `(4, 0), (4, 1), (8, 2)` — **3 runs** (better compression).

---

## 3. Implementing Scan Strategies in Lateralus

We can express scan strategies as index transformation pipelines in Lateralus. Given coordinate mapping functions, we can generate the optimal 1D pixel stream before feeding it into `encode_rle`.

```lateralus
-- Enum representing available image scan strategies
enum ScanOrder {
    RowMajor,
    ColumnMajor,
    ZOrder
}

--- Maps 2D image coordinates (x, y) to a 1D index based on scan order
fn get_linear_index(x: U32, y: U32, width: U32, order: ScanOrder) -> U32 {
    match order {
        ScanOrder::RowMajor => y * width + x,
        ScanOrder::ColumnMajor => x * height + y,
        ScanOrder::ZOrder => morton_code(x, y)
    }
}
```

### Pipeline Composition for Image Compression

Using Lateralus pipeline operators (`|>`), we construct a complete image compression pipeline that automatically selects or applies the optimal scan order:

```lateralus
fn compress_image(image: &Image, order: ScanOrder) -> PipelineResult<List<(U8, U8)>> {
    image
        |>> extract_pixels(order)
        |?> validate_pixel_depth
        |>  encode_rle
        |>| compress_with_entropy_coder
}
```

---

## 4. Benchmarking and Choosing the Best Order

How do you choose the best scan order programmatically? For dynamic images (such as video frames or GUI screen buffers), the optimal order can be determined by testing entropy or preliminary run counts across candidate orders:

```lateralus
fn select_optimal_scan(image: &Image) -> ScanOrder {
    let orders = [ScanOrder::RowMajor, ScanOrder::ColumnMajor, ScanOrder::ZOrder];
    
    orders
        |-> iter()
        |-> min_by_key(|&order| {
              let stream = extract_pixels(image, order);
              calculate_rle_byte_size(encode_rle(&stream))
            })
        |-> unwrap_or(ScanOrder::RowMajor)
}
```

### Summary Guidelines
* **Row-Major**: Best for horizontal stripes, text documents, and natural images with strong horizontal gradients.
* **Column-Major**: Best for vertical column layouts and vertical stripe patterns.
* **Z-Order / Space-Filling Curves**: Best for 2D spatial locality, quadtree-like imagery, and multi-scale texture compression where objects cluster in 2D space.