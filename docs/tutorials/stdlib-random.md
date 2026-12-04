# Tutorial: Using the `stdlib.random` Module in Lateralus

Randomness is a fundamental building block in programming, essential for randomized algorithms, simulations, testing, game development, and cryptography. The Lateralus standard library provides a robust, pipeline-friendly pseudo-random number generator (PRNG) via the `std::random` module.

In this tutorial, we will explore the core capabilities of `std::random`, covering everything from basic number generation to secure sampling and sequence shuffling.

---

## 1. Importing the Module

To use random functions in your Lateralus program, import the `random` module from the standard library using a `use` declaration:

```lateralus
use std::random
```

---

## 2. Basic Random Numbers (`random()`)

The simplest function in the module is `random()`, which returns a pseudo-random floating-point number in the half-open range `[0.0, 1.0)`.

```lateralus
use std::random

fn main() {
    let val = random::random()
    println("Random float: {val}")
}
```

Because Lateralus is pipeline-native, you can easily integrate random generators into data pipelines or transformation chains.

---

## 3. Bounded Integers (`randint`)

Often, you need a random integer between two bounds (inclusive). The `randint(min, max)` function generates a random integer where both `min` and `max` are included in the possible output set.

```lateralus
use std::random

fn roll_dice() -> Int {
    // Roll a standard 6-sided die
    return random::randint(1, 6)
}

fn main() {
    let roll = roll_dice()
    println("You rolled a {roll}!")
}
```

Using the pipeline operator `|>` to process multiple rolls:

```lateralus
use std::random

fn main() {
    // Generate 5 random integers between 1 and 100
    let rolls = range(1, 5) 
        |> map(fn(_) -> random::randint(1, 100) end)
    
    println("Random numbers: {rolls}")
}
```

---

## 4. Seeding the PRNG (`seed`)

For reproducible results—crucial in unit testing, procedural generation, and deterministic simulations—you can explicitly seed the PRNG using `seed(value)`.

```lateralus
use std::random

fn generate_deterministic_set() {
    // Seed with a fixed value
    random::seed(42)

    let a = random::randint(1, 1000)
    let b = random::randint(1, 1000)

    println("First run: {a}, {b}")
}
```

If two executions call `random::seed(42)` before generating numbers, they are guaranteed to produce the exact same sequence of pseudo-random values.

---

## 5. Floating-Point Ranges (`uniform`)

While `random()` yields values between `0.0` and `1.0`, `uniform(min, max)` lets you generate a random floating-point number within an arbitrary range `[min, max)`.

```lateralus
use std::random

fn main() {
    // Generate a temperature between -10.5 and 35.0 degrees Celsius
    let temp = random::uniform(-10.5, 35.0)
    println("Simulated temperature: {temp:.2}°C")
}
```

---

## 6. Random Choice from Collections (`choice`)

Selecting a random element from an array or list is a common pattern in games, testing fixtures, and randomized routing. The `choice(collection)` function picks a single element uniformly at random.

```lateralus
use std::random

fn main() {
    let weapons = ["Plasma Rifle", "Railgun", "Shotgun", "Energy Blade"]
    
    let selected = random::choice(weapons)
    println("Spawned weapon: {selected}")
}
```

Pipeline example selecting a random winner:

```lateralus
use std::random

fn main() {
    let contestants = ["Alice", "Bob", "Charlie", "Diana"]
    
    let winner = contestants |> random::choice()
    println("The winner is: {winner}")
}
```

---

## 7. Shuffling Sequences (`shuffle`)

To randomize the order of elements in a collection in-place, use `shuffle(collection)`. This is ideal for card games, shuffling test datasets, or randomizing playlist queues.

```lateralus
use std::random

fn main() {
    var deck = ["Ace", "King", "Queen", "Jack", "10"]
    
    println("Before shuffle: {deck}")
    random::shuffle(deck)
    println("After shuffle:  {deck}")
}
```

---

## 8. Cryptographically Secure Randomness (`secure`)

Standard PRNGs are fast, but they are predictable and unsuitable for security-sensitive operations such as generating cryptographic keys, session tokens, or password salts. 

For these use cases, use the `std::random::secure` submodule, which interfaces with the operating system's cryptographic entropy source (e.g., `/dev/urandom` or platform CSPRNG APIs).

```lateralus
use std::random::secure

fn generate_api_token() -> String {
    // Generate 32 cryptographically secure random bytes as a hex string
    let bytes = secure::bytes(32)
    return bytes |> encode_hex
}

fn main() {
    let token = generate_api_token()
    println("Secure Token: {token}")
}
```

---

## Summary Cheat Sheet

| Function | Description | Example |
| :--- | :--- | :--- |
| `random::random()` | Float in `[0.0, 1.0)` | `let f = random::random()` |
| `random::randint(min, max)` | Integer in `[min, max]` | `let i = random::randint(1, 10)` |
| `random::uniform(min, max)` | Float in `[min, max)` | `let u = random::uniform(0.5, 9.5)` |
| `random::seed(val)` | Sets PRNG seed | `random::seed(1337)` |
| `random::choice(list)` | Picks random item | `let item = random::choice(list)` |
| `random::shuffle(list)` | Shuffles list in-place | `random::shuffle(list)` |
| `secure::bytes(n)` | CSPRNG random bytes | `let b = secure::bytes(16)` |

Now you are ready to build robust, unpredictable, or fully deterministic pipelines using `std::random` in Lateralus!