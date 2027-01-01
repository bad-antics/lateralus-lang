# Tutorial: Using `stdlib.bloom` for Probabilistic Membership

The `stdlib.bloom` module provides an efficient, highly optimized Bloom filter implementation for the Lateralus programming language. A Bloom filter is a space-efficient probabilistic data structure used to test whether an element is a member of a set. 

While false positive matches are possible, false negatives are not—in other words, a query returns either "possibly in set" or "definitely not in set".

---

## 1. Importing the Module

To use the Bloom filter module in your Lateralus program, import `stdlib.bloom`:

```lateralus
use stdlib.bloom::{BloomFilter, create_filter}
```

---

## 2. Creating and Configuring a Bloom Filter

Bloom filters require two key parameters upon initialization:
1. **Expected number of items ($n$)**
2. **Acceptable false positive probability ($p$)**

Based on these parameters, `stdlib.bloom` automatically calculates the optimal bit array size ($m$) and optimal number of hash functions ($k$).

```lateralus
fn main() {
    -- Create a filter expected to hold 10,000 items with a 1% (0.01) false positive rate
    let filter = create_filter(10000, 0.01)
    
    println("Filter initialized with capacity 10,000 and target FPR 1%.")
}
```

---

## 3. Inserting Elements

You can insert any hashable type (strings, integers, bytes) into the Bloom filter using the `insert` method or via pipeline operators:

```lateralus
fn populate_cache() -> BloomFilter {
    let filter = create_filter(5000, 0.001)
    
    -- Inserting individual items
    filter.insert("user:1001")
    filter.insert("user:1002")
    filter.insert("user:1003")
    
    -- Using pipeline insertion
    ["user:1004", "user:1005", "user:1006"]
        |> iter
        |> for_each(fn(id) { filter.insert(id) })
        
    return filter
}
```

---

## 4. Testing Membership

To check whether an element exists in the filter, use the `contains` method. Because it is a probabilistic structure, handle the result accordingly:

```lateralus
fn check_user(filter: BloomFilter, user_id: string) {
    if filter.contains(user_id) {
        println("User {user_id} is *possibly* in the set (needs DB lookup to confirm).")
    } else {
        println("User {user_id} is *definitely* NOT in the set (skip DB lookup!).")
    }
}
```

### The Power of Bloom Filters (Avoiding Expensive Lookups)
In production systems, Bloom filters are commonly placed in front of slow data stores (like relational databases or disk lookups) to instantly filter out non-existent keys:

```lateralus
fn get_user_profile(user_id: string, cache: BloomFilter, db: Database) -> Result<Profile, Error> {
    if !cache.contains(user_id) {
        return Error("User does not exist") // Fast path: Zero DB IO!
    }
    
    -- Slow path: Element might exist, query database to be sure
    return db.query_profile(user_id)
}
```

---

## 5. Serializing and Exporting Filters

Filters can be exported to byte arrays or saved to disk for persistence across application restarts:

```lateralus
use stdlib.fs

fn persist_filter(filter: BloomFilter, path: string) -> Result<(), Error> {
    let bytes = filter.to_bytes()
    fs.write_file(path, bytes)
    println("Bloom filter successfully persisted to {path}")
    Ok(())
}

fn load_filter(path: string) -> Result<BloomFilter, Error> {
    let bytes = try fs.read_bytes(path)?
    let filter = BloomFilter.from_bytes(bytes)?
    Ok(filter)
}
```

---

## 6. Complete Pipeline Example

Here is a complete, idiomatic Lateralus script showcasing `stdlib.bloom` within a real-time log processor pipeline:

```lateralus
use stdlib.bloom::{create_filter}
use stdlib.log

fn main() {
    -- Track seen request UUIDs to deduplicate streams
    let seen_requests = create_filter(100000, 0.005)
    
    let stream = get_request_stream()
    
    stream
        |?> validate_request
        |> map(fn(req) {
            if seen_request.contains(req.uuid) {
                log.warn("Duplicate request detected: {req.uuid}")
                return Duplicate
            }
            seen_request.insert(req.uuid)
            return Process(req)
        })
        |> filter(fn(res) { res != Duplicate })
        |> for_each(fn(valid_req) {
            process_payload(valid_req)
        })
}
```