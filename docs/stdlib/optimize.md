# Tutorial: Numerical Optimization and Integration in `stdlib.optimize`

> **Reserved for @Abotboot** — *Tutorial Bounty ($25 funded)*

This tutorial covers the integration and minimization capabilities provided by `stdlib.optimize` in Lateralus. We will explore **Simpson's Rule** for numerical integration and **Golden-Section Search** for univariate function minimization, complete with executable code and verification test cases.

---

## 1. Overview of `stdlib.optimize`

The `stdlib.optimize` module provides lightweight, high-performance numerical routines designed for pure-function optimization and quadrature without heavy native dependencies.

- **`optimize.integrate(f, a, b, n)`**: Approximates the definite integral of a function $f(x)$ over the interval $[[a, b]]$ using composite Simpson's Rule with $n$ subintervals.
- **`optimize.minimize_scalar(f, bracket, tol)`**: Finds the local minimum of a unimodal function $f(x)$ within a given bracket using Golden-Section Search.

---

## 2. Runnable Example

Below is a complete, runnable Lateralus script demonstrating both numerical integration and scalar minimization as specified in the integration benchmarks.

```lateralus
use stdlib.optimize;

fn main() {
    -- 1. Integration: integrate x