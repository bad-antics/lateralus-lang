# UUID Helpers in Lateralus: stdlib/uuid.ltl

## 1. Introduction

`stdlib/uuid.ltl` provides UUID generation and inspection:
`uuid4()` (host builtin), `nil_uuid()`, format validation, version
extraction, case-insensitive equality, and compact/expanded forms,
plus the four RFC-4122 namespace constants.

## 2. The `stdlib/uuid.ltl` API

| Function | Notes |
|---|---|
| `uuid4()` | Random UUID via `__builtin_uuid4()` |
| `nil_uuid()` | `"00000000-0000-0000-0000-000000000000"` |
| `is_valid(s)` | Shape check only — see quirks |
| `version(s)` | `0` if invalid or char 14 not `'1'..'5'` |
| `equals(a,b)` | Case-insensitive string compare |
| `compact(s)` | Removes **all** `-` characters |
| `expand(s)` | Dash-inserts iff `len(s) == 32` |

Constants: `NAMESPACE_DNS`, `NAMESPACE_URL`, `NAMESPACE_OID`,
`NAMESPACE_X500` (RFC 4122 well-known namespaces).

## 3. Pinned Edge-Case Vectors

- **`is_valid` checks shape ONLY**: length must be exactly 36 and
  chars at indices 8/13/18/23 must be `-`. It does **not** verify
  hex digits — `"zzzzzzzz-zzzz-zzzz-zzzz-zzzzzzzzzzzz"` returns
  `true`. Wrong dash positions fail even at length 36.
- **`version`** reads `s[14]` (first char of the third group) and
  accepts `'1'`–`'5'` → int; anything else (incl. `'f'`, `'0'`,
  non-UUIDs) → `0`.
- **`equals`** lowercases both sides — case-insensitive, but it does
  not require valid UUID shape.
- **`compact`** strips every `-` (not just the four standard ones).
- **`expand`** only reformats exactly-32-char input into
  `8-4-4-4-12`; any other length is returned unchanged.

## 4. Runnable Example

`examples/uuid_tutorial.ltl` generates a v4, inspects the DNS
namespace version, compares case-insensitively, and round-trips
compact/expand — run with `lateralus run examples/uuid_tutorial.ltl`.

## 5. Exercises

1. Write `is_valid_strict` adding hex-digit verification.
2. Implement `uuid3`/`uuid5` (SHA-1/SHA-256 namespace hashing).
3. Add `from_bytes(b: list)` building a UUID from 16 bytes.
4. Write `urn(s)` → `"urn:uuid:" + compact(s)`.
