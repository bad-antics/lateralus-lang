# Lateralus Apps

## lt_logs - Log Shipper CLI

A single-file log shipper that reads, filters, batches, and outputs logs with optional encryption.

### Features

- **Multi-format input**: logfmt, JSON, syslog RFC 5424 (auto-detected)
- **Filter DSL**: regex, field equality, Aho-Corasick multi-pattern matching
- **1-minute rollups**: Automatic batching into time windows
- **Output formats**: Parquet or compressed JSON-lines
- **Encryption**: ChaCha20-Poly1305 AEAD when `--key` provided
- **Compression**: LZ4 compression for JSONL output

### Usage

```bash
# Basic usage - read from stdin, output JSONL
cat app.log | lateralus run apps/lt_logs.ltl

# Filter by regex
cat app.log | lateralus run apps/lt_logs.ltl --filter "regex ERROR"

# Filter by field value
cat app.log | lateralus run apps/lt_logs.ltl --filter "field level = error"

# Multi-pattern matching
cat app.log | lateralus run apps/lt_logs.ltl --filter "match ERROR,WARN,CRITICAL"

# Output as Parquet
cat app.log | lateralus run apps/lt_logs.ltl --output parquet

# With encryption
cat app.log | lateralus run apps/lt_logs.ltl --key $(openssl rand -hex 32)

# Write to file
cat app.log | lateralus run apps/lt_logs.ltl --out output.jsonl.lz4
```

### Implementation

Single file: `apps/lt_logs.ltl` (394 lines, 12KB)

Wires to existing stdlib modules:
- `stdlib.logfmt` - logfmt parsing
- `stdlib.json` - JSON parsing/serialization
- `stdlib.regex` - regex filtering
- `stdlib.aho_corasick` - multi-pattern matching
- `stdlib.chacha20` - ChaCha20 encryption
- `stdlib.poly1305` - Poly1305 authentication
- `stdlib.parquet` - Parquet file structure
- `stdlib.lz4` - LZ4 compression
- `stdlib.datetime` - timestamp handling
- `stdlib.io` - stdin/stdout/file I/O
- `stdlib.encoding` - hex encoding
- `stdlib.strings` - string utilities

### Bounty

Claims the `lt-logs-shipper` bounty ($350) from BOUNTIES.md.
