# Tutorial: Mastering Time and Clocks with `stdlib.time`

Welcome to the `stdlib.time` tutorial for Lateralus! Time management is critical for everything from logging and benchmarking to scheduled tasks, rate limiting, and timeouts in asynchronous pipelines.

In this tutorial, you will learn how to:
- Read current wall-clock time and high-precision monotonic clocks.
- Measure execution durations for benchmarking code.
- Format and parse date and time strings.
- Work with `Duration` types and arithmetic.
- Integrate time operations smoothly into Lateralus pipelines (`|>`).

---

## 1. Introduction to `stdlib.time`

To use the time module in your Lateralus program, import it using the `use` declaration:

```lateralus
use stdlib.time
```

The `time` module provides access to several core primitives:
- `Instant`: A monotonically non-decreasing clock reading, ideal for measuring elapsed time.
- `SystemTime`: Represents wall-clock time (UTC / local time).
- `Duration`: A span of time expressed in seconds and nanoseconds.
- `TimeZone`: Handling offsets and calendar representations.

---

## 2. Wall-Clock Time vs. Monotonic Clocks

It is important to distinguish between **Wall-Clock Time** (`SystemTime`) and **Monotonic Time** (`Instant`).

### Wall-Clock Time (`SystemTime.now`)
Wall-clock time represents the actual date and time (e.g., *April 5, 2026, 14:30:00 UTC*). It can be adjusted backward or forward by system administrators or NTP synchronization. Use it for logging, timestamps, and user displays.

```lateralus
fn log_event(msg: String) {
    let now = time.SystemTime.now()
    let formatted = time.format_rfc3339(now)
    print("[{formatted}] {msg}")
}
```

### Monotonic Clocks (`Instant.now`)
Monotonic time *never* goes backward. It is guaranteed to tick at a uniform rate regardless of system clock adjustments. Use it exclusively for measuring elapsed durations, timeouts, and performance metrics.

```lateralus
fn measure_work() {
    let start = time.Instant.now()
    
    // Perform intensive work
    heavy_computation()
    
    let elapsed = start.elapsed()
    print("Work completed in {elapsed.as_millis()} ms")
}
```

---

## 3. Benchmarking and Measuring Execution Duration

Measuring how long code takes is straightforward using `Instant`:

```lateralus
use stdlib.time

fn benchmark_pipeline() {
    let start = time.Instant.now()

    let result = get_raw_data()
        |?> parse_payload
        |> transform_records
        |> persist_batch

    let duration = start.elapsed()
    print("Pipeline execution took: {duration.as_secs_f64()} seconds")
}
```

---

## 4. Working with Durations

`Duration` represents a length of time. You can construct durations using factory functions or arithmetic:

```lateralus
// Constructing durations explicitly
let timeout = time.Duration.from_secs(5)
let short_pause = time.Duration.from_millis(250)
let nano_tick = time.Duration.from_nanos(100)

// Duration arithmetic
let total_wait = timeout + short_pause
print("Total wait time: {total_wait.as_millis()}ms")

if total_wait > time.Duration.from_secs(3) {
    print("Warning: Wait time exceeds 3 seconds!")
}
```

---

## 5. Sleeping and Async Delays

Lateralus supports blocking sleeps as well as async-friendly cooperative delays for concurrent pipelines.

### Blocking Sleep
```lateralus
fn retry_loop() {
    let mut attempts = 0
    while attempts < 3 {
        match connect_to_service() {
            Ok(conn) => return conn,
            Err(_) => {
                attempts = attempts + 1
                print("Connection failed. Retrying in 1 second...")
                time.sleep(time.Duration.from_secs(1))
            }
        }
    }
}
```

### Async / Pipeline Delay
In asynchronous pipelines (`|>>`), you can yield control using async sleep helpers:

```lateralus
async fn rate_limited_producer() {
    let items = [1, 2, 3, 4, 5]
    for item in items {
        item |> send_to_queue
        // Pause 500ms between emissions
        await time.sleep_async(time.Duration.from_millis(500))
    }
}
```

---

## 6. Parsing and Formatting Dates

Formatting timestamps into human-readable strings or parsing incoming strings is built directly into `stdlib.time`.

```lateralus
use stdlib.time

fn handle_timestamp_request() {
    let current = time.SystemTime.now()

    // Format to RFC 3339 / ISO 8601 standard format
    let iso_string = time.format_rfc3339(current)
    print("Current ISO timestamp: {iso_string}")

    // Parse an RFC 3339 string back into a SystemTime
    let parsed_res = time.parse_rfc3339("2026-04-05T12:00:00Z")
    match parsed_res {
        Ok(t) => print("Successfully parsed timestamp!"),
        Err(e) => print("Failed to parse time string: {e}")
    }
}
```

---

## 7. Pipeline Integration Idioms

Because Lateralus is a pipeline-native language, time utilities fit naturally into data transformation chains.

Here is an example of timestamping events in a logging and telemetry pipeline:

```lateralus
use stdlib.time

fn process_telemetry_stream(event_stream) {
    event_stream
        // Attach current wall-clock timestamp to every event
        |> map(fn(event) {
            {
                ...event,
                timestamp: time.SystemTime.now() |> time.format_rfc3339
            }
        })
        // Filter out stale events older than 30 seconds
        |> filter(fn(event) {
            let parsed_time = time.parse_rfc3339(event.timestamp).unwrap()
            let age = time.SystemTime.now().duration_since(parsed_time)
            age < time.Duration.from_secs(30)
        })
        // Batch and dispatch
        |> batch_dispatch
}
```

---

## Summary

You are now equipped to handle time in Lateralus! 
- Use **`SystemTime`** for wall-clock timestamps and calendar dates.
- Use **`Instant`** for monotonic measurements and benchmarking.
- Use **`Duration`** and arithmetic for timeouts and intervals.
- Leverage `|> ` and `|?>` operators to seamlessly integrate time checks into robust data pipelines.