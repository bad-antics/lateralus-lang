# Standard Library Tutorial: `stdlib.lru`

The `stdlib.lru` module provides a thread-safe, high-performance Least Recently Used (LRU) cache with optional Time-To-Live (TTL) expiration. It is commonly used for memoizing expensive computations, rate limiting, and caching database or network responses.

---

## 1. Basic Usage

To use the LRU cache, import `stdlib.lru` and create a cache instance using `lru.new(capacity)`.

```lateralus
use stdlib.lru

fn main() {
    -- Create an LRU cache with a maximum capacity of 3 items
    let cache = lru.new(3)

    -- Insert key-value pairs
    cache.set("a", 10)
    cache.set("b", 20)
    cache.set("c", 30)

    -- Retrieve values using get()
    let val_a = cache.get("a")
    print("Value for 'a': {val_a}") -- Output: Some(10)

    -- 'a' was just accessed, so 'b' is now the least recently used item.
    -- Inserting a 4th item will evict 'b'.
    cache.set("d", 40)

    print("Contains 'b'? {cache.contains("b")}") -- Output: false
    print("Contains 'a'? {cache.contains("a")}") -- Output: true
}
```

---

## 2. Pipeline Integration

Lateralus's pipeline operators (`|>`) integrate seamlessly with cache lookups and computations. A common pattern is checking the cache first, and upon a cache miss, computing the value and updating the cache.

```lateralus
use stdlib.lru

let cache = lru.new(100)

fn expensive_computation(n: Int) -> Int {
    -- Simulate heavy work
    n * n
}

fn get_or_compute(n: Int) -> Int {
    match cache.get(n) {
        Some(val) => val,
        None => {
            let computed = expensive_computation(n)
            cache.set(n, computed)
            computed
        }
    }
}

fn main() {
    let result = 12 |> get_or_compute
    print("Result: {result}")
}
```

---

## 3. TTL (Time-To-Live) Expiration

For time-sensitive data (such as API tokens or frequently changing database records), you can configure an LRU cache with a TTL using `lru.with_ttl(capacity, duration_ms)`.

```lateralus
use stdlib.lru
use stdlib.time

fn main() {
    -- Create cache with capacity of 50 and TTL of 5000 milliseconds (5 seconds)
    let cache = lru.with_ttl(50, 5000)

    cache.set("session_token", "abc123xyz")

    -- Immediately available
    print(cache.get("session_token")) -- Some("abc123xyz")

    -- Simulate waiting or expiration check
    -- After 5 seconds, cache.get() will automatically return None and evict the key.
}
```

---

## 4. Monitoring Cache Performance

You can inspect cache statistics such as hit count, miss count, and current size to tune your application performance.

```lateralus
use stdlib.lru

fn main() {
    let cache = lru.new(10)

    cache.set("x", 100)
    let _ = cache.get("x") -- Hit
    let _ = cache.get("y") -- Miss

    let stats = cache.stats()
    print("Hits: {stats.hits}")
    print("Misses: {stats.misses}")
    print("Hit Ratio: {stats.hit_ratio * 100}%")
    print("Current Size: {cache.size()}")
}
```

---

## Summary of API Functions

| Function / Method | Description |
|-------------------|-------------|
| `lru.new(capacity)` | Creates a new LRU cache with the specified capacity. |
| `lru.with_ttl(capacity, ttl_ms)` | Creates an LRU cache with capacity and expiration TTL in milliseconds. |
| `cache.set(key, value)` | Inserts or updates a key-value pair. |
| `cache.get(key)` | Retrieves a value by key, returning `Option<V>` and marking it recently used. |
| `cache.contains(key)` | Checks if a key exists without updating recency. |
| `cache.remove(key)` | Removes a key from the cache. |
| `cache.clear()` | Empties the entire cache. |
| `cache.size()` | Returns the current number of items stored. |
| `cache.stats()` | Returns hit/miss metrics and hit ratio. |