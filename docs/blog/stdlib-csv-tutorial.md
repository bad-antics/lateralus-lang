# CSV in Lateralus: stdlib/csv.ltl

## 1. Introduction

`stdlib/csv.ltl` parses and generates comma-separated values with
support for quoted fields, escaped quotes, custom delimiters, and
header-keyed records. It is a pragmatic RFC-4180 subset — a few
non-standard quirks are pinned below.

## 2. The `stdlib/csv.ltl` API

| Function | Signature | Returns |
|---|---|---|
| `parse` | `(text, delimiter)` | `list` of rows (`list[str]`) |
| `parse_dict` | `(text, delimiter)` | `list` of header-keyed maps |
| `generate` | `(rows, delimiter)` | CSV text ending in `\n` |
| `generate_dict` | `(records, headers, delimiter)` | CSV text with header row |

Empty `delimiter` falls back to `","`.

## 3. Pinned Edge-Case Vectors

- **Line handling**: input is split on `\n`, each line `trim`ed,
  blank lines skipped. `"a,b\n\n1,2\n"` → 2 rows.
- **Quotes**: `"` toggles `in_quotes` **anywhere** outside quotes —
  not only at field start. Inside quotes, `""` collapses to a literal
  `"`; a lone `"` closes quote mode and following chars append to the
  same field until the delimiter.
  - `"a,b",c` → `["a,b","c"]`; `"a""b",c` → `["a\"b","c"]`
- **Empty fields**: `"a,,c"` → `["a","","c"]`.
- **Custom delimiter**: `"a;b\n1;2"` with `";"` → two columns.
- **`parse_dict`**: first row = headers; each record gets every
  header key — short rows yield `""` for missing columns, extra
  columns are ignored. Fewer than 2 rows → `[]`.
- **`generate`** escapes a field iff it contains the delimiter, `"`,
  or `\n`: wraps in quotes and doubles internal quotes.
  `generate([["a\"b","x,y"]],",")` → `"a""b","x,y"\n`.
  With delimiter `";"`, a comma does **not** trigger quoting.
- **`generate` always appends a trailing `\n`** — even for `[]`
  (which yields `"\n"`).
- **`generate_dict`** uses `has_key` — missing keys emit empty
  fields; header order follows the `headers` argument.

## 4. Runnable Example

`examples/csv_tutorial.ltl` parses quoted input, builds records,
generates escaped CSV, and round-trips it — run with
`lateralus run examples/csv_tutorial.ltl`.

## 5. Exercises

1. Add `\r\n` handling (strip trailing `\r` per line).
2. Implement RFC-strict quote rules (quotes only at field start).
3. Write `to_json(rows)` converting parsed rows to JSON text.
4. Add `parse_tsv`/`generate_tsv` wrappers pinning `\t` delimiter.
