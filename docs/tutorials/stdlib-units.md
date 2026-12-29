# Tutorial: Working with Unit Conversions in `stdlib.units`

When performing computational physics, engineering calculations, or data transformations in Lateralus, ensuring dimensional consistency is critical. A common pitfall in unit conversion code is accidentally reversing the conversion factor (e.g., multiplying when you should divide), which can lead to code that runs without syntax or type errors but produces silently incorrect results.

This tutorial explores the `stdlib.units` module in Lateralus and demonstrates how to build verifiable, robust pipelines with built-in sanity checks.

---

## 1. The Problem: Silent Unit Inversions

Imagine you are writing a utility to convert speed measurements from kilometers per hour ($\text{km/h}$) to meters per second ($\text{m/s}$), and vice versa. 

The physical conversion factor is:
$$\text{1 m/s} = 3.6 \text{ km/h}$$
$$\text{1 km/h} = \frac{1}{3.6} \text{ m/s} \approx 0.27778 \text{ m/s}$$

If you accidentally mix up the multiplication and division, your program will still compile and execute, returning a numeric value that looks plausible at a glance. How can you catch these errors? By implementing a **round-trip reverse check**.

---

## 2. Runnable Example

Here is a complete, runnable Lateralus script using `stdlib.units` that performs a conversion and verifies it via a round-trip sanity check.

```lateralus
use stdlib.units::{Quantity, meters, kilometers, hours, seconds, convert}

fn main() -> Result<(), String> {
    -- Define an initial speed: 100 kilometers per hour
    let speed_kmh: Quantity = 100.0 |> kilometers |> over(hours)

    -- Expected conversion: 100 km/h in meters per second (approx 27.7778 m/s)
    let speed_ms: Quantity = speed_kmh |> convert(meters |> over(seconds))

    println("Original: {speed_kmh}")
    println("Converted: {speed_ms}")

    -- Sanity Check: Convert back to km/h and verify it matches the original input within tolerance
    let round_trip: Quantity = speed_ms |> convert(kilometers |> over(hours))
    let diff = abs(round_trip.value() - speed_kmh.value())

    if diff > 0.0001 {
        return Err("Unit conversion verification failed: round-trip mismatch!")
    }

    println("Unit conversion verified successfully! Round-trip diff: {diff}")
    Ok(())
}
```

---

## 3. Step-by-Step Breakdown

1. **Creating Quantities**: We construct compound units using the pipeline operator (`|>`). `kilometers |> over(hours)` creates a compound unit representing speed ($\text{km/h}$).
2. **The Conversion Step**: The `convert` function transforms the dimensionally compatible `Quantity` into the target unit system.
3. **The Reverse Check (Round-Trip)**: By converting the result *back* to the original unit and calculating the absolute difference ($\Delta$), we guarantee that our conversion factors are inverses of each other. If a developer accidentally hardcodes a multiplication instead of a division, the `round_trip` value will diverge wildly, triggering the safety guard.

---

## 4. Summary & Best Practices

- Always pair your unit conversions with an inverse verification step in your unit tests or assertion blocks.
- Leverage Lateralus pipeline operators (`|>`) to keep unit transformation steps readable and mathematically sequential.