# Tutorial: Bounded Object Pools with `stdlib.pool`

In high-performance applications, frequently allocating and deallocating objects can cause memory fragmentation and garbage collection pressure. Lateralus provides a built-in bounded object pool via the `stdlib.pool` module to efficiently manage and reuse instances.

In this tutorial, we will:
1. Initialize a bounded object pool.
2. Acquire and release items using the public API.
3. Observe state changes using a pinned vector trace.

---

## Example Program

Save the following code as `pool_example.lat`:

```lateralus
--- Bounded Object Pool Example using stdlib.pool
use stdlib.pool::{ObjectPool, PoolConfig}

record Connection {
    id: Int,
    active: Bool
}

fn main() {
    print("Initializing object pool...")
    
    let config = PoolConfig {
        capacity: 3,
        reset_fn: fn(conn: Connection) -> Connection {
            return Connection { id: conn.id, active: false }
        }
    }

    let p = ObjectPool.new(config, fn() -> Connection {
        return Connection { id: 0, active: true }
    })

    print("--- Initial Pool State ---")
    print("Pool size: " + p.size())
    print("Available items: " + p.available())

    -- Acquire items from the pool
    let c1 = p.acquire()
    let c2 = p.acquire()

    print("--- After Acquiring 2 Items ---")
    print("Available items: " + p.available())

    -- Return an item back to the pool
    p.release(c1)

    print("--- After Releasing 1 Item ---")
    print("Available items: " + p.available())
}
```

---

## Running the Example

Run the script against the repository version of Lateralus:

```bash
lateralus run pool_example.lat
```

### Expected Output

```text
Initializing object pool...
--- Initial Pool State ---
Pool size: 3
Available items: 3
--- After Acquiring 2 Items ---
Available items: 1
--- After Releasing 1 Item ---
Available items: 2
```