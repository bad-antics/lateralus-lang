# Tutorial: Mastering Error Handling with `std.result`

In Lateralus, writing robust software requires handling errors gracefully without resorting to exceptions that disrupt control flow. The standard library module `std.result` provides the foundational `Result<T, E>` algebraic data type for representing operations that can either succeed (`Ok(T)`) or fail (`Err(E)`).

This tutorial covers everything you need to know to leverage `std.result` effectively in your Lateralus applications.

---

## 1. What is `Result<T, E>`?

`Result` is an enum defined in the standard library with two variants:
- `Ok(T)`: The operation succeeded, containing a value of type `T`.
- `Err(E)`: The operation failed, containing an error of type `E`.

```lateralus
use std::result::{Result, Ok, Err}

fn divide(numerator: Int, denominator: Int) -> Result<Int, String> {
    if denominator == 0 {
        Err("division by zero")
    } else {
        Ok(numerator / denominator)
    }
}
```

---

## 2. Inspecting Results with Pattern Matching

The most explicit way to handle a `Result` is through `match` expressions. This ensures all code paths—both success and failure—are accounted for.

```lateralus
let res = divide(10, 2)

match res {
    Ok(val) => print("Result is: {val}"),
    Err(err) => print("Error occurred: {err}"),
}
```

---

## 3. Fallible Pipelines (`|?>`)

Lateralus introduces the fallible pipeline operator `|?>` to streamline chaining operations that return a `Result`. If any step in the pipeline returns an `Err`, short-circuiting occurs and the error propagates immediately.

```lateralus
use std::result::Result

fn parse_port(raw: String) -> Result<Int, String> { ... }
fn validate_port(port: Int) -> Result<Int, String> { ... }
fn bind_port(port: Int) -> Result<Socket, String> { ... }

fn setup_server(raw_input: String) -> Result<Socket, String> {
    raw_input
        |?> parse_port
        |?> validate_port
        |?> bind_port
}
```

If `parse_port` succeeds, its inner value is passed directly to `validate_port`. If it fails, `setup_server` immediately returns the corresponding `Err`.

---

## 4. Helper Methods & Combinators

The `std.result` module provides several helper methods on `Result` instances to transform and extract values safely:

### `is_ok()` and `is_err()`
Check the variant without unpacking:
```let valid = result.is_ok()```

### `unwrap_or(default)`
Extract the `Ok` value or return a fallback default if it is an `Err`:
```lateralus
let port = parse_port("invalid").unwrap_or(8080)
```

### `map` and `map_err`
Transform the inner success or error value respectively:
```lateralus
let doubled = divide(10, 2).map(|x| x * 2) // Ok(10)
```

---

## 5. Real-World Example: Configuration Parser

Here is a complete, production-grade example demonstrating configuration loading with robust error management:

```lateralus
use std::result::{Result, Ok, Err}
use std::io

record Config {
    host: String,
    port: Int,
}

fn load_config(path: String) -> Result<Config, String> {
    let content = io::read_file(path)
        |?> |f| Ok(f) // Adapt I/O error to string if needed
        
    let host = extract_host(content)
        |?> validate_host
        
    let port = extract_port(content)
        |?> parse_port

    Ok(Config { host, port })
}
```

---

## Summary

- Use `Result<T, E>` for explicit, type-safe error handling.
- Leverage `|?>` for clean, readable error propagation across pipelines.
- Always handle errors gracefully using pattern matching or fallback combinators like `unwrap_or`.