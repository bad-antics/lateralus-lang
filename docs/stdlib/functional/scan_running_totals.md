# Tutorial: Running Totals with `scan`

The `stdlib.functional` module provides powerful higher-order functions for sequence processing in Lateralus. One of the most versatile functions for stateful transformations is `scan`. 

Unlike `fold` (or `reduce`), which returns only the final accumulated value, `scan` returns a list of *all* intermediate accumulation steps. This makes it ideal for computing **running totals**, moving averages, and cumulative statistics.

## How `scan` Works

The signature of `scan` is:

```lateralus
scan : (Acc, T -> Acc) -> Acc -> List[T] -> List[Acc]
```

- **Folder function**: Takes the current accumulator (`Acc`) and the next element (`T`), returning the new accumulator.
- **Initial value**: The starting accumulator value.
- **Input list**: The sequence of elements to process.
- **Return value**: A list containing the initial accumulator followed by each intermediate accumulation step.

---

## Runnable Example

Below is a complete, runnable Lateralus program demonstrating how to compute running totals for both a nonempty list and an empty list using the pipeline operator `|>`.

```lateralus
use std.functional::{scan}

fn main() -> Unit {
    -- 1. Nonempty list running total
    let numbers = [1, 2, 3, 4, 5]
    
    let running_totals = numbers 
        |> scan(|acc, x| acc + x, 0)

    print(running_totals)
    -- Pinned Expected Result: [0, 1, 3, 6, 10, 15]

    -- 2. Empty list running total
    let empty_numbers: List[Int] = []
    
    let empty_running_totals = empty_numbers 
        |> scan(|acc, x| acc + x, 0)

    print(empty_running_totals)
    -- Pinned Expected Result: [0]
}
```

## Explanation of Results

1. **Nonempty List (`[1, 2, 3, 4, 5]` with initial `0`)**:
   - Initial state: `[0]`
   - After `1`: `0 + 1 = 1` -> `[0, 1]`
   - After `2`: `1 + 2 = 3` -> `[0, 1, 3]`
   - After `3`: `3 + 3 = 6` -> `[0, 1, 3, 6]`
   - After `4`: `6 + 4 = 10` -> `[0, 1, 3, 6, 10]`
   - After `5`: `10 + 5 = 15` -> `[0, 1, 3, 6, 10, 15]`

2. **Empty List (`[]` with initial `0`)**:
   - Since there are no elements to process, `scan` returns just the initial accumulator state: `[0]`.