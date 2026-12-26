# Tutorial: Serialization in Lateralus (`stdlib.serialize`)

Welcome to the `stdlib.serialize` tutorial! In Lateralus, robust data interchange is essential for everything from pipeline persistence to network communication and configuration management. The `serialize` standard library module provides high-performance, type-safe serialization and deserialization primitives for various formats, primarily focusing on JSON and binary streams.

---

## 1. Introduction

The `stdlib.serialize` module allows you to:
- Convert Lateralus records and primitives into byte arrays or strings.
- Parse external byte payloads or JSON strings back into strongly-typed Lateralus structs.
- Handle fallible parsing operations safely using Lateralus pipeline operators (`|?>`).

To use serialization in your project, make sure to import the module at the top of your source file:

```lateralus
use stdlib.serialize
```

---

## 2. Basic JSON Serialization

JSON is the lingua franca for APIs, configuration files, and inter-service communication. Let's define a user record and serialize it to a JSON string, then deserialize it back.

```lateralus
use stdlib.serialize

record User {
    id: Int,
    username: String,
    active: Bool,
}

fn main() {
    let u = User {
        id: 42,
        username: "grug_dev",
        active: true,
    }

    // Serialize User record to JSON string
    let json_str = u |> serialize.to_json()
    print("Serialized JSON: {json_str}")

    // Deserialize back into a User record using the fallible pipeline operator
    let parsed_user = json_str |>| serialize.from_json::<User>()

    match parsed_user {
        Ok(user) => print("Successfully decoded user: {user.username} (ID: {user.id})"),
        Err(err) => print("Failed to parse JSON: {err}"),
    }
}
```

---

## 3. Binary Serialization for High-Performance Pipelines

When performance is critical—such as in embedded systems, game state serialization, or high-throughput logging pipelines (`LogReaper`)—JSON text parsing can introduce unnecessary overhead. Lateralus provides binary serialization primitives via `serialize.to_binary` and `serialize.from_binary`.

```lateralus
use stdlib.serialize

record SensorTelemetry {
    sensor_id: Int,
    temperature: Float,
    timestamp: Int,
}

fn process_telemetry(telemetry: SensorTelemetry) {
    // Pack struct into a compact byte array
    let bytes = telemetry |> serialize.to_binary()
    print("Packed {bytes.length()} bytes of telemetry data.")

    // Transmit or store bytes...
    
    // Unpack from binary payload
    let decoded = bytes |>| serialize.from_binary::<SensorTelemetry>()
    
    match decoded {
        Ok(t) => print("Sensor {t.sensor_id} reported temp: {t.temperature}C"),
        Err(e) => print("Binary deserialization error: {e}"),
    }
}
```

---

## 4. Error Handling in Serialization Pipelines

Because external inputs (like incoming network streams or user-submitted files) can be malformed, serialization functions always return fallible results (`Result<T, SerializationError>`). 

Using Lateralus's native `try/recover` blocks or fallible collectors (`|>|`), you can gracefully handle corrupt payloads without crashing your application.

```lateralus
use stdlib.serialize

fn safe_config_load(raw_data: String) -> Config {
    let config = try {
        raw_data 
            |>| serialize.from_json::<Config>()
            |> unwrap_or_default_config()
    } recover err {
        print("Warning: failed to load config ({err}). Falling back to defaults.")
        Config::default()
    }

    return config
}
```

---

## 5. Summary

- **Import**: Always `use stdlib.serialize`.
- **JSON**: Use `serialize.to_json()` and `serialize.from_json::<T>()`.
- **Binary**: Use `serialize.to_binary()` and `serialize.from_binary::<T>()` for maximum performance.
- **Pipelines**: Combine with `|?>` or `|>|` to handle validation errors safely and idiomatically.