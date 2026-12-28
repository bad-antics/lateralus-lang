# lt-logs-shipper

`apps/lt_logs.ltl` reads log lines from stdin — logfmt, JSON and
syslog RFC 5424, detected per line — filters them with a small DSL,
batches matches into 1-minute rollups, and emits the rollups as
compressed JSON-lines or Parquet, optionally sealed with
ChaCha20-Poly1305.

```text
level=error                  field equals        level!=info   not equals
msg~=db.*timeout             field regex         re:timeout|refused
ac:timeout,refused,panic     Aho-Corasick        timeout       substring
terms join with AND / &&, optional NOT prefix
```

Each rollup is
`{"window_start","count","by_level","by_service","lines"}` for one
minute window (from the line's `ts`/`timestamp`/`time` or syslog
timestamp; unparseable timestamps land in `"unknown"`).

## Honest status: not yet a native binary

The bounty asks for a single `.ltl` file compilable via
`lateralus c`. **That part does not work today, and this PR does not
pretend it does.** Verified against the compiler in tree
(2026-12-27):

| Blocker | Reproducer | Result |
| --- | --- | --- |
| `import stdlib.<module>` does not resolve | `import stdlib.logfmt` then call `parse("a=1")` | `NameError: name 'parse' is not defined` (Python target) |
| `char_at` / `bytes_of` / `regex_match` undefined | call any of them (stdlib/logfmt, parquet, regex use them) | `NameError` (Python), link error (C) |
| No argv/stdin builtin | `argv()`, `stdin_readline()` | `NameError`; `input()` works on Python target only, undefined on C |
| C backend: `list` type unmapped | `fn f() -> list { return [] }` via `lateralus c` + gcc | `error: unknown type name 'list'` (306 such errors for this file) |
| C backend: nested lists | `let a = [[1,2]]; a[0][1] = 9` via `lateralus c` + gcc | incompatible-type errors in generated C |
| Lexer: `"{"` string literal | `return s == "{"` | parse error at EOF (this file writes `chr(123)`) |

What ships instead, and what is proven:

- **`apps/lt_logs.ltl`** — one combined-source file with the needed
  stdlib parts embedded and rewritten onto builtins that exist:
  logfmt (`stdlib/logfmt.ltl`), flat JSON objects
  (`stdlib/json.ltl` is `@python`-backed), a regex subset engine
  (`stdlib/regex.ltl` needs the missing `regex_match`),
  Aho-Corasick (`stdlib/aho_corasick.ltl`, dict-free),
  Parquet framing + Thrift-compact footer (`stdlib/parquet.ltl`
  provides framing/constants, explicitly not a full encoder),
  ChaCha20 + Poly1305 (`stdlib/chacha20.ltl`, `stdlib/poly1305.ltl`).
  It **runs today on the Python target**: stdin via `input()` until
  EOF. Because there is no argv, `--filter/--format/--key` are the
  `CONFIG_*` constants at the top of the file; because there is no
  binary stdout, gzip/Parquet/sealed payloads print as hex.
  Its gzip is stored-block DEFLATE (valid gzip, no ratio);
  `CONFIG_NONCE_HEX` must be changed per run if sealing — nonce
  reuse under one key breaks ChaCha20-Poly1305 confidentiality.
- **`tests/lt_logs_reference.py`** — the same logic as an executable
  specification with the real CLI
  (`--filter/--format jsonl|jsonl.gz|parquet/--key/--nonce/--out`),
  full regex, epoch timestamps, real DEFLATE, raw binary output.
- **`tests/test_lt_logs.py`** — 21 tests: all three parsers, every
  DSL operator, Aho-Corasick, rollups, gzip round-trip, Parquet
  framing/footer, RFC 8439 AEAD + Poly1305 test vectors, tamper
  rejection, CLI end-to-end, **and** the `.ltl` file compiled with
  the in-tree compiler and run on the same sample (its sealed
  envelope unseals in the reference; its Parquet has the same
  schema/footer). Parquet output is verified structurally
  (magic, footer, schema) — not with pyarrow, which is not a repo
  dependency.

When the backend gaps close (stdlib imports, `char_at`/`bytes_of`/
`regex_match`, argv/stdin, C `list`/nested-list support), the
embedded sections can be deleted in favour of imports and
`lateralus c apps/lt_logs.ltl` should be re-tested against
`tests/test_lt_logs.py` before anyone claims a native binary.

## Reference CLI

```bash
python3 tests/lt_logs_reference.py --filter 'level!=info AND ac:timeout,refused' \
    --format jsonl.gz < app.log > rollups.jsonl.gz
python3 tests/lt_logs_reference.py --format parquet --key <64-hex> \
    < app.log > rollups.parquet.sealed   # LTLE1 envelope, see module docstring
```

`--key` is 64 hex chars (32 bytes); the envelope is
`b"LTLE1" + nonce(12, random) + ciphertext + tag(16)`, RFC 8439
ChaCha20-Poly1305 with empty AAD.
