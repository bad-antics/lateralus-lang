# Working with JSON in Lateralus: The `stdlib/json` Tutorial

Welcome to the `stdlib/json` tutorial for Lateralus! JSON manipulation is essential for config management, API integration, and data processing. In this tutorial, we will explore the complete API offered by Lateralus for parsing, querying, transforming, and serializing JSON payloads.

---

## 1. Overview of Features

The `stdlib/json` module provides a rich set of utilities:
- **Parsing & Serialization**: `parse`, `try_parse`, `stringify`, `pretty`
- **Path Operations**: `get_path`, `set_path`, `delete_path`
- **Structural Transforms**: `flatten`, `unflatten`, `merge`
- **Validation & Inspection**: `validate_schema`, `count_keys`, `pluck_deep`
- **File I/O**: `load_file`, `save_file`

---

## 2. Runnable Example: Service Configuration

Below is a runnable Lateralus example demonstrating how to load, inspect, modify, and serialize a service configuration file.

```lateralus
-- Example: Service Config Management
import "stdlib/json"

fn main() {
    let raw_config = '{
        "service": {
            "name": "auth-gateway",
            "port": 8080,
            "ssl": {
                "enabled": true,
                "cert": "/etc/ssl/certs/server.crt"
            }
        },
        "endpoints": ["/login", "/logout", "/token"]
    }'

    // 1. Parse JSON
    let config = JSON.parse(raw_config)
    println("Service Name: " + JSON.get_path(config, "service.name"))

    // 2. Modify configuration using set_path
    JSON.set_path(config, "service.port", 9000)
    
    // 3. Pretty print updated configuration
    let pretty_output = JSON.pretty(config)
    println(pretty_output)
}
```

---

## 3. Detailed API Reference

### Parsing & Error Handling
- `JSON.parse(text: str) -> any`: Parses a JSON string, raising an error on syntax failure.
- `JSON.try_parse(text: str) -> any`: Parses a JSON string, returning `nil` instead of raising on failure.

### Path Navigation
- `JSON.get_path(obj: any, path: str) -> any`: Retrieves a nested value using dot notation (e.g. `"a.b.c"`).
- `JSON.set_path(obj: any, path: str, value: any)`: Sets or creates a nested value at the given path.
- `JSON.delete_path(obj: any, path: str)`: Removes a key at the specified path.

### Restructuring & Utilities
- `JSON.flatten(obj: any) -> dict`: Flattens a nested dictionary into single-level dot-separated keys.
- `JSON.unflatten(flat: dict) -> dict`: Reconstructs a nested dictionary from flat dot-separated keys.
- `JSON.merge(a: dict, b: dict) -> dict`: Deep merges two dictionaries.
- `JSON.validate_schema(obj: any, schema: dict) -> bool`: Validates types and required fields against a schema.
- `JSON.count_keys(obj: any) -> int`: Counts all primitive and container keys recursively.
- `JSON.pluck_deep(obj: any, key: str) -> list`: Extracts all values matching a given key across all nesting levels.

---

## 4. Reproducing Checks and Test Vectors

You can run the test suite and verify JSON fixtures using the Lateralus test runner:

```bash
python3 -m pytest tests/test_full_pipeline.py
```