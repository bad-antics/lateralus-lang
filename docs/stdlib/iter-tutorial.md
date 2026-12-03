# Standard Library Tutorial: `stdlib.iter`

The `stdlib.iter` module provides powerful, lazy, and composable iteration primitives for Lateralus. Iterators in Lateralus do not allocate collections eagerly; instead, they represent sequences of values computed on demand. Combined with pipeline operators (`|>`), `stdlib.iter` enables expressive, high-performance data processing pipelines.

---

## 1. Overview & Core Concepts

An **Iterator** is any type that implements the `Iterator` trait, requiring a single core method:
- `next() -> Option<T>`: Advances the iterator and returns the next element, or `None` if the iteration is complete.

Iterators are **lazy**: operations like `map` and `filter` do not execute immediately when called. They return new iterators that defer computation until an element is explicitly requested via a consumer method like `collect()` or `fold()`.

---

## 2. Importing the Module

To use the iterator module, import it at the top of your Lateralus source file:

```lateralus
use stdlib.iter
```

---

## 3. Creating Iterators

You can create iterators from collections, ranges, or generator functions.

### From Collections (Lists, Arrays)
```lateralus
let numbers = [1, 2, 3, 4, 5]
let it = iter.from(numbers)
```

### Infinite and Numeric Ranges
```lateralus
// Counting from 1 to 10 (exclusive upper bound)
let range_it = iter.range(1, 11)

// Infinite counting starting at 0
let infinite_it = iter.count(0)
```

---

## 4. Iterator Adapters (Transformations)

Adapters take an existing iterator and return a new lazy iterator with modified behavior.

### `map`
Transforms each element using a closure function.

```lateralus
let doubled = [1, 2, 3]
    |> iter.from
    |> iter.map(fn(x) { x * 2 })
    |> iter.collect()

// doubled is [2, 4, 6]
```

### `filter`
Retains only elements that satisfy a predicate predicate function.

```lateralus
let evens = [1, 2, 3, 4, 5, 6]
    |> iter.from
    |> iter.filter(fn(x) { x % 2 == 0 })
    |> iter.collect()

// evens is [2, 4, 6]
```

### `take` and `drop`
Limits or skips elements in the sequence.

```lateralus
// Take the first 3 elements of an infinite sequence
let first_three = iter.count(1)
    |> iter.take(3)
    |> iter.collect()

// first_three is [1, 2, 3]

// Skip the first 3 elements
let skipped = [1, 2, 3, 4, 5]
    |> iter.from
    |> iter.drop(3)
    |> iter.collect()

// skipped is [4, 5]
```

### `zip` and `enumerate`
Combines multiple iterators or attaches indices.

```lateralus
// Enumerate indices with values
let indexed = ["a", "b", "c"]
    |> iter.from
    |> iter.enumerate()
    |> iter.collect()

// indexed is [(0, "a"), (1, "b"), (2, "c")]
```

---

## 5. Consumer Methods (Terminal Operations)

Consumers evaluate the iterator chain, executing computations and returning final results (such as collections, sums, or booleans).

### `collect`
Gathers all elements into a concrete collection (e.g., a list or vector).

```lateralus
let collected = iter.range(1, 4) |> iter.collect()
```

### `fold` (Reduce)
Accumulates a value by applying a function to each element and an accumulator.

```lateralus
let sum = [1, 2, 3, 4]
    |> iter.from
    |> iter.fold(0, fn(acc, x) { acc + x })

// sum is 10
```

### `any` and `all`
Checks conditions across the sequence.

```lateralus
let has_negative = [1, -2, 3]
    |> iter.from
    |> iter.any(fn(x) { x < 0 }) // true

let all_positive = [1, 2, 3]
    |> iter.from
    |> iter.all(fn(x) { x > 0 }) // true
```

---

## 6. Complete Example: Data Processing Pipeline

Here is a realistic pipeline combining multiple adapters to process user records efficiently:

```lateralus
use stdlib.iter

record User {
    name: String,
    age: Int,
    active: Bool,
}

fn main() {
    let users = [
        User(name: "Alice", age: 30, active: true),
        User(name: "Bob", age: 17, active: true),
        User(name: "Charlie", age: 25, active: false),
        User(name: "Diana", age: 22, active: true),
    ]

    // Find names of all active users aged 21 or older
    let eligible_names = users
        |> iter.from
        |> iter.filter(fn(u) { u.active })
        |> iter.filter(fn(u) { u.age >= 21 })
        |> iter.map(fn(u) { u.name })
        |> iter.collect()

    print(eligible_names) 
    // Output: ["Alice", "Diana"]
}
```

---

## Best Practices
1. **Prefer Lazy Chaining**: Chain `filter` and `map` operations freely; they incur zero intermediate collection overhead until `collect()` or a consumer is invoked.
2. **Infinite Iterators**: Always use `take()` or short-circuiting consumers (`find()`, `any()`) when working with infinite generators like `iter.count()` to prevent infinite loops.