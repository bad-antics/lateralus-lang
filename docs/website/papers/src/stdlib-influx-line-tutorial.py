"""
Title: Writing Sensor Readings in InfluxDB Line Protocol Locally Without a Server
Author: Lateralus Engineering
Date: 2026-04-21
Category: Tutorial / Standard Library
Abstract:
    A practical, zero-dependency tutorial demonstrating how to format sensor
    telemetry into InfluxDB line protocol locally using the Lateralus standard
    library (`stdlib.influx_line`), explaining tag escaping and type suffixes.
"""

from lateralus_lang.compiler import Compiler, Target

ARTICLE_TITLE = "Writing Sensor Readings in InfluxDB Line Protocol Locally Without a Server"

CONTENT = """
# Tutorial: Writing Sensor Readings in InfluxDB Line Protocol Locally Without a Server

In this tutorial, you will learn how to take a raw sensor reading in [Lateralus](https://lateralus.dev)
and format it into a single line of **InfluxDB Line Protocol** locally—completely without
needing an InfluxDB server, network connection, or database setup.

We will use the standard library module `stdlib.influx_line` to construct our line,
exploring why tag values with spaces (like `north bay`) must be properly escaped,
and why integer counters are written with the `3i` type suffix instead of plain `3`.

---

## 1. The Sensor Reading Data Model

Imagine an environmental monitoring sensor deployed in the **North Bay** district
recording ambient temperature, humidity, and a reboot count:

- **Measurement:** `environment`
- **Tag:** `location = north bay` (note the embedded space)
- **Fields:**
  - `temp = 22.5` (float)
  - `humidity = 64` (integer count)
- **Timestamp:** `1713700000000000000` (nanoseconds since epoch)

In InfluxDB Line Protocol, this data must adhere strictly to the format:
```text
measurement,tag_key=tag_value field_key=field_value timestamp
```

---

## 2. Writing the Lateralus Script

Create a file named `sensor_export.ltl`:

```ltl
import stdlib.influx_line;

fn main() -> str {
    // Construct line protocol record locally
    let line = influx_line::format(
        "environment",
        {"location": "north bay"},
        {"temp": 22.5, "count": 3},
        1713700000000000000
    );
    return line;
}
```

---

## 3. Running the Command

Run the script locally using the Lateralus bytecode interpreter:

```bash
lateralus run sensor_export.ltl
```

### Exact Expected Output

```text
environment,location=north\ bay count=3i,temp=22.5 1713700000000000000
```

---

## 4. Key Takeaways & InfluxDB Rules

1. **Tag Escaping (`north bay` → `north\\ bay`):**
   InfluxDB line protocol reserves commas, equals signs, and spaces in tag keys and
   tag values as separators. Any whitespace in tag values must be escaped with a
   backslash (rendered as `north\\ bay`). Fields, however, do not escape spaces in string values.

2. **Integer Suffixes (`3` → `3i`):**
   By default, numeric literals in many languages and wire formats are treated as floats
   or generic numbers. InfluxDB line protocol requires integer fields to be explicitly
   suffixed with `i` (e.g., `count=3i`), whereas floating-point numbers omit the suffix
   (`temp=22.5`).

3. **Checking Without the Timestamp:**
   In testing or when dealing with dynamic clocks, you can omit or ignore the trailing timestamp
   portion to verify the exact measurement, tags, and fields:
   ```ltl
   let partial = influx_line::format_fields_only("environment", {"location": "north bay"}, {"temp": 22.5, "count": 3});
   // Expected: environment,location=north\\ bay count=3i,temp=22.5
   ```
"""

def render() -> str:
    return f"# {ARTICLE_TITLE}\n\n{CONTENT}"

if __name__ == "__main__":
    print(render())