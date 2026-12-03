# Tutorial: Working with CSV Data in Lateralus (`std.csv`)

The Lateralus standard library provides the `std.csv` module for robust, pipeline-native CSV (Comma-Separated Values) parsing and generation. Because Lateralus is designed around pipelines (`|>`) and algebraic data types, processing tabular data is both ergonomic and performant.

In this tutorial, you will learn how to:
1. Import and use `std.csv`.
2. Parse CSV strings and files into structured records.
3. Transform CSV data using pipeline operators.
4. Handle malformed CSV safely using fallible pipelines (`|?>`).
5. Write records back out to CSV format.

---

## 1. Quick Start: Parsing a CSV String

Let's start by parsing a simple CSV string containing user information.

```lateralus
use std::csv
use std::io

fn main() {
    let csv_data = "id,name,role,active\n1,Alice,Engineer,true\n2,Bob,Security,false\n3,Charlie,DevOps,true"

    -- Parse the CSV string into a list of records
    let result = csv_data |> csv.parse()

    match result {
        Ok(records) => {
            io.println("Successfully parsed {records.len()} rows.")
            for row in records {
                io.println("User {row.get("name")} is a {row.get("role")}")
            }
        }
        Err(e) => {
            io.println("Failed to parse CSV: {e}")
        }
    }
}
```

---

## 2. Using Pipeline Transformations

A major strength of Lateralus is combining standard library modules with pipelines. Suppose we want to filter only active users, extract their names, and uppercase them.

```lateralus
use std::csv
use std::io
use std::string

fn process_users(raw_csv: string) -> Result<List<string>, string> {
    raw_csv
        |?> csv.parse()
        |>> filter(row => row.get("active") == "true")
        |>> map(row => row.get("name") |> string.upper())
}
```

Notice the use of:
- `|?>`: The fallible pipeline operator, which safely propagates errors if `csv.parse()` fails.
- `|>>`: The async/collection pipeline operator for batch operations over lists.

---

## 3. Handling Custom Delimiters and Headers

Not all CSV files use commas. Tab-separated values (TSV) or semicolon-separated values are common in enterprise and security logs. `std.csv` supports custom configurations via option records.

```lateralus
use std::csv
use std::io

fn parse_custom_logs() {
    let log_data = "timestamp;ip;event\n12:00;192.168.1.1;LOGIN_FAIL\n12:01;10.0.0.5;LOGIN_SUCCESS"

    let config = csv.Config {
        delimiter: ';',
        has_header: true,
        quote_char: '"'
    }

    let records = log_data |> csv.parse_with_config(config)

    match records {
        Ok(rows) => {
            for row in rows {
                if row.get("event") == "LOGIN_FAIL" {
                    io.println("Alert! Failed login from IP: {row.get("ip")}")
                }
            }
        }
        Err(err) => io.println("Log parse error: {err}")
    }
}
```

---

## 4. Writing CSV Data

Generating CSV output from internal records is just as straightforward. Use `csv.stringify()` or `csv.Writer`.

```lateralus
use std::csv
use std::io

fn export_users() {
    let users = [
        ["id", "name", "status"],
        ["1", "Alice", "Active"],
        ["2", "Bob", "Away"]
    ]

    let csv_output = users |> csv.stringify()
    
    -- Write to standard output or file
    io.println(csv_output)
}
```

---

## 5. Summary & Best Practices

- **Always handle errors**: Use `|?>` or explicit `match` blocks when parsing untrusted user or file inputs.
- **Leverage records**: `std.csv` automatically maps header columns to record keys for clean, named field access (`row.get("field_name")`).
- **Memory efficiency**: For massive datasets, prefer streaming iterators over `csv.parse()` to keep memory footprints low.