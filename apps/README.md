# apps/

Small command-line programs written in Lateralus, each a single `.ltl`
file you can run with `lateralus run` or transpile with `lateralus c`.

## lt-logs — log shipper (`lt_logs.ltl`)

Reads log lines on stdin (logfmt, JSON, or syslog RFC 5424 — mixed
freely, detected per line), keeps the ones that match a small filter
expression, batches them into 1-minute rollups, and writes each rollup
as an LZ4-compressed JSON-lines file or a Parquet file, optionally
sealed with ChaCha20-Poly1305.

```sh
# Plain JSON lines for the matched records, one window at a time
printf 'ts=2026-11-30T10:00:01Z level=error service=api msg="db timeout"\n' \
  | lateralus run apps/lt_logs.ltl --out -

# One LZ4-compressed JSON-lines file per 1-minute window
lateralus run apps/lt_logs.ltl --filter 'level=error' --out ./rollups < app.log

# Parquet instead (readable by pyarrow / DuckDB / Spark)
lateralus run apps/lt_logs.ltl --format parquet --out ./rollups < app.log

# Seal every rollup (KEY is 64 hex chars, or @PATH to read it from a file)
lateralus run apps/lt_logs.ltl --key 000102...1f --out ./rollups < app.log
lateralus run apps/lt_logs.ltl cat --key 000102...1f rollups/*.enc
lateralus run apps/lt_logs.ltl decrypt --key 000102...1f rollups/x.enc > x.lz4

# Built-in checks (45 checks, no input needed)
lateralus run apps/lt_logs.ltl selftest
```

Options: `--filter EXPR` (repeatable, all must match), `--format
jsonl|parquet`, `--out DIR` (`-` = plain JSON lines on stdout),
`--key KEY|@PATH`, `--input auto|logfmt|json|syslog`, `--window SECS`
(default 60).

Filter language: `level=error`, `status!=200`, `msg~"time(d)?out"`,
`~"^GET /api"` (whole raw line), `has(panic, "out of memory")`,
`msg has(oom, killed)`, combined with `and` / `or` / `not` / `(...)`.
Fields are `level` (lowercased; `err` → `error`, `warning` → `warn`),
`msg`, `format`, `ts`, plus every key of the parsed line (syslog adds
`host`, `app`, `procid`, `msgid`, `facility`, and SD params as
`sdid.name`).

Output: one file per window, `lt-logs-<window start>-<seq>.<ext>`
(`.jsonl.lz4` or `.parquet`, plus `.enc` when sealed), and one JSON
summary line per file on stdout. A sealed file is `LTLE 0x01 |
nonce(12) | ciphertext | tag(16)` — standard RFC 8439
ChaCha20-Poly1305 with the 5-byte header as associated data, so
Python's `cryptography` library (or any RFC 8439 implementation) can
open it. The Parquet files use PLAIN encoding, UNCOMPRESSED, one row
group, columns `ts` (INT64, TIMESTAMP_MILLIS), `level`, `msg`,
`format`, `fields` (BYTE_ARRAY UTF8, the fields map as JSON) — they
read back cleanly with pyarrow.

Every capability wires to an existing stdlib module: `logfmt`,
`regex`, `aho_corasick`, `lz4`, `parquet`, `chacha20`, `poly1305`
(JSON goes through the `json_parse` / `json_encode` builtins, as
`stdlib/jwt.ltl` and `stdlib/http.ltl` do). Making that possible took
a small runtime fix in this PR — `import <stdlib module>` used to be
silently dropped by the Python backend, so no stdlib module could be
used from a program at all (see `tests/test_stdlib_import.py`).

### Known limitation: native binary

`lateralus c apps/lt_logs.ltl` transpiles to C99 fine, but `gcc` on
that output fails — the C backend emits `map`/`list` types and
un-hoisted lambdas it never defines. That is pre-existing: the repo's
own `examples/hello.ltl` fails the same way. The Python backend
(`lateralus run`) is the working path until the C backend is fixed.
