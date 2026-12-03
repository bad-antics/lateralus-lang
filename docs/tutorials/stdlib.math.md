# Tutorial: Mastering `std:math` in Lateralus

Welcome to the `std:math` tutorial for Lateralus! The standard library `math` module provides robust mathematical constants, standard arithmetic helpers, trigonometric and logarithmic functions, and precision handling—all fully integrated with Lateralus's pipeline operators (`|>`).

---

## 1. Importing the Math Module

To use the math module in your Lateralus programs, import it via the `use` declaration:

```lateralus
use std:math
```

---

## 2. Mathematical Constants

`std:math` provides common high-precision floating-point constants for calculations:

* `std:math.PI` — $\pi \approx 3.141592653589793$
* `std:math.E` — Euler's number $e \approx 2.718281828459045$
* `std:math.TAU` — $\tau = 2\pi \approx 6.283185307179586$
* `std:math.PHI` — Golden ratio $\phi \approx 1.618033988749895$

### Example: Calculating the Area of a Circle

```lateralus
use std:math

fn circle_area(radius: Float) -> Float {
    radius 
    |> fn(r) r * r 
    |> fn(r_squared) r_squared * std:math.PI
}

fn main() {
    let radius = 5.0
    let area = circle_area(radius)
    print("Area of circle with radius {radius} is {area}")
}
```

---

## 3. Basic Arithmetic & Absolute Values

The module contains helper utilities for standard numeric transformations:

* `std:math.abs(x)` — Absolute value of `x`.
* `std:math.ceil(x)` — Ceiling (round toward $+\infty$).
* `std:math.floor(x)` — Floor (round toward $-\infty$).
* `std:math.round(x)` — Nearest integer rounding.
* `std:math.sqrt(x)` — Square root.
* `std:math.pow(base, exp)` — Exponentiation ($base^{exp}$).

### Example: Bounding and Normalization Pipeline

```lateralus
use std:math

fn process_signal(raw_signal: Float) -> Float {
    raw_signal
    |> std:math.abs
    |> fn(v) std:math.pow(v, 2.0)
    |> std:math.sqrt
    |> std:math.round
}
```

---

## 4. Trigonometry

All trigonometric functions accept angles in **radians**. To convert degrees to radians, use the relation $\text{radians} = \text{degrees} \times (\pi / 180)$.

* `std:math.sin(x)`
* `std:math.cos(x)`
* `std:math.tan(x)`
* `std:math.asin(x)`
* `std:math.acos(x)`
* `std:math.atan(x)`

### Example: Waveform Sampling

```lateralus
use std:math

fn wave_amplitude(time: Float, frequency: Float) -> Float {
    time 
    |> fn(t) t * frequency 
    |> fn(tf) tf * std:math.TAU
    |> std:math.sin
}
```

---

## 5. Logarithms and Exponents

For exponential decay, growth models, and log scales:

* `std:math.exp(x)` — Computes $e^x$.
* `std:math.ln(x)` — Natural logarithm ($\ln x$).
* `std:math.log2(x)` — Base-2 logarithm ($\log_2 x$).
* `std:math.log10(x)` — Base-10 logarithm ($\log_{10} x$).

---

## 6. Error Handling & Fallible Pipelines

Many mathematical domains (like square roots of negative numbers or division by zero) can fail. In Lateralus, fallible operations integrate seamlessly with fallible pipelines (`|?>`):

```lateralus
use std:math

fn safe_sqrt(value: Float) -> Result<Float, String> {
    if value < 0.0 {
        return Error("Cannot compute square root of negative number")
    }
    Ok(std:math.sqrt(value))
}

fn compute_pipeline(input: Float) {
    let result = input 
        |?> safe_sqrt 
        |?> fn(v) v * 10.0
    
    match result {
        Ok(val) => print("Success: {val}"),
        Error(err) => print("Math Error: {err}")
    }
}
```

---

## Summary

You now know how to leverage `std:math` for constants, numeric transforms, trigonometry, and resilient pipeline math in Lateralus. Check out the rest of the standard library documentation for more modules!