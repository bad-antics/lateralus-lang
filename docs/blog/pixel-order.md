# Sort pixel updates by tile, row and column with one unsigned key

Suppose a renderer receives a batch of dirty pixel coordinates. You want to visit each tile in turn, sweeping left to right across each row. How do you give three sort fields to a function that takes only a list of integers?

For 256 × 256 tiles, a coordinate fits neatly into the four bytes that [radix_sort_u32](../../stdlib/radix_sort.ltl) processes. Put the most important field at the high end.

| Bits | Field | Range |
| --- | --- | --- |
| 31–16 | Tile ID | 0–65535 |
| 15–8 | Row | 0–255 |
| 7–0 | Column | 0–255 |

Think of the key as a pixel number. A whole tile contains 65,536 pixels and a row contains 256. Moving down one row adds 256, enough to put its first pixel just past the previous row’s last pixel. The shifts below compute those offsets, and OR combines the disjoint fields.

## Try the boundary cases

Save this as `pixel.ltl` in a scratch directory. The first blank line separates the example from the module when concatenated.
```

fn pixel_key(tile: int, row: int, col: int) -> int {
    return (tile << 16) | (row << 8) | col
}

let keys = [pixel_key(256, 0, 0), pixel_key(0, 1, 0), pixel_key(255, 255, 255), pixel_key(0, 0, 255), pixel_key(65535, 255, 255), pixel_key(0, 0, 0), pixel_key(0, 1, 0)]
let ordered = radix_sort_u32(keys)
let pos = 0
while pos < len(ordered) {
    let key = ordered[pos]
    println([key >> 16, (key >> 8) & 255, key & 255])
    pos = pos + 1
}
```

The module distributes keys into byte buckets from low to high. Each pass appends keys in encounter order, so sorting by row preserves column order within each row. The last two passes do the same for the two bytes of the tile ID. On the way back out, shifting alone would leave the tile ID attached to the row. The mask keeps just the low byte.

## Check the output

Save this fixed output as `expected.txt` beside the example, including the final newline.

```text
[0, 0, 0]
[0, 0, 255]
[0, 1, 0]
[0, 1, 0]
[255, 255, 255]
[256, 0, 0]
[65535, 255, 255]
```

From the repository root with the Lateralus CLI installed, set `demo` to your scratch directory and run the following in a POSIX shell.

```sh
demo=/path/to/scratch
cat stdlib/radix_sort.ltl "$demo/pixel.ltl" > "$demo/combined.ltl"
lateralus run "$demo/combined.ltl" > "$demo/actual.txt" &&
  diff -u "$demo/expected.txt" "$demo/actual.txt"
```

A successful comparison prints nothing. Look closely at tile 255’s last pixel and tile 256’s first. Their keys are `0x00FFFFFF` and `0x01000000`. Skipping the final byte pass would reverse that pair. The repeated coordinate also shows that sorting keeps duplicates.

## Where the encoding breaks

Reject out-of-range values before packing. Column 256 spills into the row field, making (0, 0, 256) indistinguishable from (0, 1, 0). Masking an invalid column would silently send it to column zero. If your tiles are wider, allocate more bits to the column and reduce the tile range accordingly.

This example orders locations only. If two updates to the same pixel carry different colors, keep the updates in arrival order in a queue per key and sort the distinct keys before draining those queues.
