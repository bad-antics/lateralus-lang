# InfluxDB Line Protocol Serialization and Parsing in Lateralus

Lateralus provides robust built-in support for the InfluxDB Line Protocol via the `stdlib/influx_line.ltl` standard library module. This tutorial covers the specification, escaping mechanics, typed field encoding, single-pass streaming tokenization, and roundtrip parsing.

---

## 1. Specification Overview

The InfluxDB Line Protocol is a text-based format used to write metrics to InfluxDB. A single line record represents a single data point and consists of four comma- or space-separated components:

```text
measurement[,tag_key=tag_val,...] field_key=field_val[,...] [timestamp]
```

1. **Measurement**: The name of the metric (e.g., `cpu_usage`).
2. **Tag Set**: Optional key-value pairs separated by commas. Tag keys and values are strings used for indexing and fast filtering.
3. **Field Set**: Required key-typed-value pairs separated by commas. Fields hold actual metric measurements (integers, floats, booleans, or strings).
4. **Timestamp**: Optional integer UNIX nanosecond timestamp.

---

## 2. Escaping Mechanics

Because spaces, commas, and equals signs carry structural meaning in the Line Protocol, characters within identifiers and string fields must be properly escaped using backslashes (`\`):

* **Measurements**: Escape commas (`,`) and spaces (` `).
* **Tag Keys, Tag Values, and Field Keys**: Escape commas (`,`), equals signs (`=`), and spaces (` `).
* **String Field Values**: Escape double-quotes (`"`) and backslashes (`\`).

Lateralus provides dedicated escaping functions in `stdlib/influx_line.ltl`:
- `escape_measurement(s)`
- `escape_ident(s)`
- `escape_string_field(s)`

---

## 3. Typed Field Encoding

InfluxDB distinguishes between numeric types, booleans, and strings:
- **Integers**: Must be suffixed with an `i` (e.g., `123i`).
- **Floats**: Standard floating-point representation (e.g., `45.67`).
- **Booleans**: Stored as `true` or `false`.
- **Strings**: Enclosed in double quotes (with internal quotes escaped).

Helper builders in the module (`field_int`, `field_float`, `field_bool`, `field_string`) automate this encoding.

---

## 4. Runnable Companion Example

You can explore the complete runnable time-series telemetry exporter and parser roundtrip in:
- `examples/influx_line_tutorial.ltl`

---

## 5. Test Suite

Comprehensive test vectors verifying exact line encoding, escaping rules, and parser resilience are available in:
- `tests/stdlib_influx_line_tutorial.ltl`