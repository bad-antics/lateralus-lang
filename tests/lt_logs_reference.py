#!/usr/bin/env python3
"""Python reference implementation of apps/lt_logs.ltl (lt-logs-shipper).

Why this file exists
--------------------
The bounty asks for a single ``apps/lt_logs.ltl`` compilable to a
native binary via ``lateralus c``.  As shipped in this repo that is
not currently possible (verified 2026-12-27 against the compiler in
tree; see apps/lt_logs.README.md for the exact reproducers):

* ``import stdlib.<module>`` does not resolve — the imported names
  are simply undefined at run time;
* ``char_at`` / ``bytes_of`` / ``regex_match`` (used by
  stdlib/logfmt.ltl, stdlib/parquet.ltl, stdlib/regex.ltl) are not
  defined by either code generator;
* there is no argv or stdin builtin (``input()`` exists on the Python
  target only, and is undefined on the C target);
* the C backend cannot compile nested lists / dicts, which every
  relevant stdlib module uses.

So ``apps/lt_logs.ltl`` is a single combined-source file with the
needed stdlib parts embedded and rewritten onto the builtins that do
exist, and this module is the executable specification of the same
logic: identical parsers, filter DSL, 1-minute rollups, output
formats and ChaCha20-Poly1305 envelope, proven by
``tests/test_lt_logs.py``.  When the blockers above are fixed, the
.ltl file should be diffed against this reference, not rewritten.

CLI (reference):
    lt_logs_reference.py [--filter DSL] [--format jsonl|jsonl.gz|parquet]
                         [--key HEX64] [--nonce HEX24] [--out FILE]
                         [--window SECONDS] < access.log

Filter DSL (terms joined by ``AND`` / ``&&``, optional ``NOT`` prefix):
    level=error                  field equals
    level!=info                  field not equals
    msg~=db.*timeout             field matches regex (search)
    re:timeout|refused           regex search over the whole line
    ac:timeout,refused,panic     Aho-Corasick: any pattern occurs
    timeout                      bare substring of the whole line

Input lines may freely mix logfmt, JSON objects and syslog RFC 5424;
the format is detected per line.  Matched lines are batched into
1-minute rollups keyed by the line's timestamp (``ts``/``timestamp``/
``time`` field, or the syslog timestamp; lines without a parseable
timestamp land in the ``unknown`` window).  Each rollup is
``{"window_start", "count", "by_level", "by_service", "lines"}`` where
``lines`` holds the parsed field dicts.

With ``--key`` (64 hex chars = 32 bytes) the whole output payload is
sealed with ChaCha20-Poly1305 (RFC 8439 AEAD, no AAD) in this
envelope: ``b"LTLE1" + nonce(12) + ciphertext + tag(16)``.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import struct
import sys
from collections import Counter, deque
from datetime import datetime, timezone

# --- Parsing: logfmt / JSON / syslog RFC 5424 --------------------------

_SEVERITY = ["fatal", "fatal", "fatal", "error",
             "warn", "info", "info", "debug"]  # RFC 5424 severity 0..7


def parse_logfmt(line: str) -> dict:
    """Parse ``k=v k="quoted v" bare`` into a dict (stdlib/logfmt.ltl)."""
    fields: dict[str, str] = {}
    i, n = 0, len(line)
    while i < n:
        while i < n and line[i] == " ":
            i += 1
        if i >= n:
            break
        start = i
        while i < n and line[i] not in "= ":
            i += 1
        key = line[start:i]
        value = ""
        if i < n and line[i] == "=":
            i += 1
            if i < n and line[i] == '"':
                i += 1
                buf = []
                while i < n and line[i] != '"':
                    if line[i] == "\\" and i + 1 < n:
                        buf.append(line[i + 1])
                        i += 2
                    else:
                        buf.append(line[i])
                        i += 1
                value = "".join(buf)
                if i < n:
                    i += 1  # closing quote
            else:
                start = i
                while i < n and line[i] != " ":
                    i += 1
                value = line[start:i]
        if key:
            fields[key] = value
    return fields


def _flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(_flatten(value, f"{prefix}{key}." if prefix else f"{key}.")
                       if isinstance(value, (dict, list))
                       else {f"{prefix}{key}": value})
    elif isinstance(obj, list):
        out[prefix.rstrip(".")] = json.dumps(obj, separators=(",", ":"))
    else:
        out[prefix.rstrip(".")] = obj
    return out


_SYSLOG_RE = re.compile(
    r"^<(\d{1,3})>(\d)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"
    r"(\[(?:[^\]]|\](?!\s))*\](?:\s*\[(?:[^\]]|\](?!\s))*\])*|-)\s?(.*)$",
    re.DOTALL)
_SD_RE = re.compile(r'\[([^\s\]]+)((?:\s+[^\s=\]]+="[^"]*")*)\]')
_SD_PARAM_RE = re.compile(r'([^\s=\]]+)="([^"]*)"')


def parse_syslog(line: str) -> dict | None:
    """Parse one RFC 5424 line, or return None if it is not one."""
    m = _SYSLOG_RE.match(line)
    if not m:
        return None
    pri, _ver, ts, host, app, procid, msgid, sd, msg = m.groups()
    pri = int(pri)
    fields = {
        "ts": "" if ts == "-" else ts,
        "level": _SEVERITY[pri % 8],
        "facility": str(pri // 8),
        "host": "" if host == "-" else host,
        "service": "" if app == "-" else app,
        "procid": "" if procid == "-" else procid,
        "msgid": "" if msgid == "-" else msgid,
        "msg": msg,
    }
    if sd != "-":
        for sd_id, params in _SD_RE.findall(sd):
            for key, value in _SD_PARAM_RE.findall(params):
                fields[f"{sd_id}.{key}"] = value
    return fields


def parse_line(line: str) -> dict:
    """Detect the format of one line and return its fields as strings."""
    text = line.strip()
    if text.startswith("<"):
        parsed = parse_syslog(text)
        if parsed is not None:
            parsed["_format"] = "syslog"
            return parsed
    if text.startswith("{"):
        try:
            obj = json.loads(text)
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            fields = {k: (v if isinstance(v, str) else json.dumps(v)
                          if isinstance(v, (dict, list)) else str(v).lower()
                          if isinstance(v, bool) else str(v))
                      for k, v in _flatten(obj).items()}
            fields["_format"] = "json"
            return fields
    fields = parse_logfmt(text)
    fields["_format"] = "logfmt"
    return fields


# --- Aho-Corasick (stdlib/aho_corasick.ltl) ----------------------------

class AhoCorasick:
    """Multi-pattern search: goto/fail/output automaton, O(n + matches)."""

    def __init__(self, patterns):
        self.patterns = [p for p in patterns if p]
        self.goto: list[dict] = [{}]
        self.fail: list[int] = [0]
        self.output: list[list[int]] = [[]]
        for pid, pattern in enumerate(self.patterns):
            node = 0
            for ch in pattern:
                nxt = self.goto[node].get(ch)
                if nxt is None:
                    nxt = len(self.goto)
                    self.goto[node][ch] = nxt
                    self.goto.append({})
                    self.fail.append(0)
                    self.output.append([])
                node = nxt
            self.output[node].append(pid)
        queue = deque()
        for child in self.goto[0].values():
            self.fail[child] = 0
            queue.append(child)
        while queue:
            node = queue.popleft()
            for ch, child in self.goto[node].items():
                fallback = self.fail[node]
                while fallback and ch not in self.goto[fallback]:
                    fallback = self.fail[fallback]
                self.fail[child] = self.goto[fallback].get(ch, 0)
                if self.fail[child] == child:
                    self.fail[child] = 0
                self.output[child] = (self.output[child]
                                      + self.output[self.fail[child]])
                queue.append(child)

    def find_all(self, text: str):
        """[(pattern_id, end_index_exclusive), ...] in scan order."""
        hits, node = [], 0
        for i, ch in enumerate(text):
            while node and ch not in self.goto[node]:
                node = self.fail[node]
            node = self.goto[node].get(ch, 0)
            hits.extend((pid, i + 1) for pid in self.output[node])
        return hits

    def contains_any(self, text: str) -> bool:
        node = 0
        for ch in text:
            while node and ch not in self.goto[node]:
                node = self.fail[node]
            node = self.goto[node].get(ch, 0)
            if self.output[node]:
                return True
        return False


# --- Filter DSL --------------------------------------------------------

_TERM_SPLIT = re.compile(r"\s+(?:AND|&&)\s+")


class Filter:
    """Compiled DSL filter; see the module docstring for the grammar."""

    def __init__(self, dsl: str = ""):
        self.terms = []
        for raw in _TERM_SPLIT.split(dsl.strip()) if dsl.strip() else []:
            term = raw.strip()
            negated = False
            if term.upper().startswith("NOT "):
                negated, term = True, term[4:].strip()
            self.terms.append((negated, self._compile(term)))

    @staticmethod
    def _compile(term: str):
        if term.startswith("ac:"):
            automaton = AhoCorasick(term[3:].split(","))
            return lambda fields, line: automaton.contains_any(line)
        if term.startswith("re:"):
            pattern = re.compile(term[3:])
            return lambda fields, line: pattern.search(line) is not None
        m = re.match(r"^([A-Za-z0-9_.-]+)(!=|~=|=)(.*)$", term, re.DOTALL)
        if m:
            field, op, value = m.groups()
            if op == "=":
                return lambda fields, line: fields.get(field, "") == value
            if op == "!=":
                return lambda fields, line: fields.get(field, "") != value
            pattern = re.compile(value)
            return lambda fields, line: (
                pattern.search(fields.get(field, "")) is not None)
        return lambda fields, line: term in line

    def matches(self, fields: dict, line: str) -> bool:
        return all(pred(fields, line) != negated
                   for negated, pred in self.terms)


# --- 1-minute rollups --------------------------------------------------

def window_start(fields: dict, window_seconds: int = 60) -> str:
    raw = ""
    for key in ("ts", "timestamp", "time", "@timestamp"):
        if fields.get(key):
            raw = str(fields[key])
            break
    if not raw:
        return "unknown"
    epoch = None
    try:
        epoch = float(raw)
        if epoch > 1e11:  # milliseconds
            epoch /= 1000.0
    except ValueError:
        text = raw.replace("Z", "+00:00")
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return "unknown"
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        epoch = moment.timestamp()
    start = int(epoch // window_seconds) * window_seconds
    return datetime.fromtimestamp(start, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def rollup(records, window_seconds: int = 60):
    """Batch (fields, raw_line) records into per-window rollup dicts."""
    buckets: dict[str, list] = {}
    for fields, _raw in records:
        buckets.setdefault(window_start(fields, window_seconds),
                           []).append(fields)
    out = []
    for window in sorted(buckets, key=lambda w: (w == "unknown", w)):
        lines = buckets[window]
        out.append({
            "window_start": window,
            "count": len(lines),
            "by_level": dict(sorted(Counter(
                f.get("level", "") for f in lines).items())),
            "by_service": dict(sorted(Counter(
                f.get("service", f.get("app", "")) for f in lines).items())),
            "lines": lines,
        })
    return out


def process(lines, dsl: str = "", window_seconds: int = 60):
    """Parse + filter + roll up an iterable of raw log lines."""
    filt = Filter(dsl)
    matched = []
    for line in lines:
        if not line.strip():
            continue
        fields = parse_line(line)
        if filt.matches(fields, line.strip()):
            matched.append((fields, line.strip()))
    return rollup(matched, window_seconds)


# --- Output: JSON lines (optionally gzipped) ---------------------------

def emit_jsonl(rollups, compress: bool = False) -> bytes:
    text = "".join(json.dumps(r, sort_keys=True, separators=(",", ":"))
                   + "\n" for r in rollups)
    data = text.encode("utf-8")
    if compress:
        # mtime=0: same rollups in -> same bytes out.
        data = gzip.compress(data, compresslevel=9, mtime=0)
    return data


# --- Output: Parquet ---------------------------------------------------
# Minimal but real Parquet writer: PLAIN encoding, required fields,
# one row group, Thrift-compact FileMetaData footer, PAR1 framing
# (stdlib/parquet.ltl provides the framing/constants but explicitly
# not a full encoder; this is that encoder for our fixed schema):
#   window_start BYTE_ARRAY/UTF8, count INT64,
#   by_level / by_service / lines BYTE_ARRAY/UTF8 (JSON text)

def _zz(n: int) -> int:
    return (n << 1) ^ (n >> 63) if n < 0 else n << 1


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


# Thrift compact types
_CT_BYTE, _CT_I16, _CT_I32, _CT_I64 = 3, 4, 5, 6
_CT_BINARY, _CT_LIST, _CT_STRUCT = 8, 9, 12


def _field(last_id: int, field_id: int, ctype: int) -> bytes:
    delta = field_id - last_id
    if 0 < delta <= 15:
        return bytes([(delta << 4) | ctype])
    return bytes([ctype]) + struct.pack(">h", field_id)


def _t_i32(last, fid, value):
    return _field(last, fid, _CT_I32) + _varint(_zz(value)), fid


def _t_i64(last, fid, value):
    return _field(last, fid, _CT_I64) + _varint(_zz(value)), fid


def _t_binary(last, fid, data: bytes):
    return (_field(last, fid, _CT_BINARY) + _varint(len(data)) + data), fid


def _t_list_header(last, fid, elem_ctype, size):
    head = _field(last, fid, _CT_LIST)
    if size < 15:
        head += bytes([(size << 4) | elem_ctype])
    else:
        head += bytes([0xF0 | elem_ctype]) + _varint(size)
    return head, fid


_PARQUET_COLUMNS = [  # (name, parquet Type, converted type or None)
    ("window_start", 6, 0),   # BYTE_ARRAY, UTF8
    ("count", 2, None),       # INT64
    ("by_level", 6, 0),
    ("by_service", 6, 0),
    ("lines", 6, 0),
]


def _plain_values(name: str, rollups) -> bytes:
    out = bytearray()
    for r in rollups:
        if name == "count":
            out += struct.pack("<q", r["count"])
        elif name == "window_start":
            data = r["window_start"].encode()
            out += struct.pack("<i", len(data)) + data
        else:
            data = json.dumps(r[name], sort_keys=True,
                              separators=(",", ":")).encode()
            out += struct.pack("<i", len(data)) + data
    return bytes(out)


def _page_header(num_values: int, page_size: int) -> bytes:
    # DataPageHeader{1:num_values, 2:encoding=PLAIN(0),
    #                3:def_level_enc=RLE(3), 4:rep_level_enc=RLE(3)}
    inner, last = b"", 0
    for fid, value in ((1, num_values), (2, 0), (3, 3), (4, 3)):
        chunk, last = _t_i32(last, fid, value)
        inner += chunk
    inner += b"\x00"
    # PageHeader{1:type=DATA_PAGE(0), 2:uncompressed, 3:compressed,
    #            5:data_page_header}
    out, last = b"", 0
    for fid, value in ((1, 0), (2, page_size), (3, page_size)):
        chunk, last = _t_i32(last, fid, value)
        out += chunk
    out += _field(last, 5, _CT_STRUCT) + inner + b"\x00"
    return out


def emit_parquet(rollups) -> bytes:
    body = bytearray(b"PAR1")
    columns_meta = []
    for name, ptype, _conv in _PARQUET_COLUMNS:
        page = _plain_values(name, rollups)
        header = _page_header(len(rollups), len(page))
        offset = len(body)
        body += header + page
        columns_meta.append((name, ptype, offset, len(header) + len(page)))

    # SchemaElement list: root + one required element per column.
    schema, last = _t_list_header(0, 2, _CT_STRUCT, len(_PARQUET_COLUMNS) + 1)
    root, rlast = b"", 0
    chunk, rlast = _t_binary(rlast, 4, b"schema")
    root += chunk
    chunk, rlast = _t_i32(rlast, 5, len(_PARQUET_COLUMNS))
    root += chunk + b"\x00"
    schema += root
    for name, ptype, conv in _PARQUET_COLUMNS:
        elem, elast = b"", 0
        chunk, elast = _t_i32(elast, 1, ptype)
        elem += chunk
        chunk, elast = _t_i32(elast, 3, 0)  # REQUIRED
        elem += chunk
        chunk, elast = _t_binary(elast, 4, name.encode())
        elem += chunk
        if conv is not None:
            chunk, elast = _t_i32(elast, 6, conv)
            elem += chunk
        schema += elem + b"\x00"

    # RowGroup{1:columns, 2:total_byte_size, 3:num_rows}
    cols, clast = _t_list_header(0, 1, _CT_STRUCT, len(columns_meta))
    for name, ptype, offset, size in columns_meta:
        # ColumnMetaData{1:type, 2:encodings[PLAIN,RLE], 3:path,
        #   4:codec=UNCOMPRESSED, 5:num_values, 6:total_uncompressed,
        #   7:total_compressed, 9:data_page_offset}
        meta, mlast = b"", 0
        chunk, mlast = _t_i32(mlast, 1, ptype)
        meta += chunk
        chunk, mlast = _t_list_header(mlast, 2, _CT_I32, 2)
        meta += chunk + _varint(_zz(0)) + _varint(_zz(3))
        chunk, mlast = _t_list_header(mlast, 3, _CT_BINARY, 1)
        meta += chunk + _varint(len(name)) + name.encode()
        chunk, mlast = _t_i32(mlast, 4, 0)
        meta += chunk
        chunk, mlast = _t_i64(mlast, 5, len(rollups))
        meta += chunk
        chunk, mlast = _t_i64(mlast, 6, size)
        meta += chunk
        chunk, mlast = _t_i64(mlast, 7, size)
        meta += chunk
        chunk, mlast = _t_i64(mlast, 9, offset)
        meta += chunk + b"\x00"
        # ColumnChunk{3:meta_data}
        cols += _field(0, 3, _CT_STRUCT) + meta + b"\x00"
    row_group, glast = cols, 1
    chunk, glast = _t_i64(glast, 2, sum(c[3] for c in columns_meta))
    row_group += chunk
    chunk, glast = _t_i64(glast, 3, len(rollups))
    row_group += chunk + b"\x00"

    # FileMetaData{1:version, 2:schema, 3:num_rows, 4:row_groups,
    #              6:created_by}
    footer, flast = b"", 0
    chunk, flast = _t_i32(flast, 1, 1)
    footer += chunk
    # schema already carries its field-2 header
    footer += schema
    flast = 2
    chunk, flast = _t_i64(flast, 3, len(rollups))
    footer += chunk
    chunk, flast = _t_list_header(flast, 4, _CT_STRUCT, 1)
    footer += chunk + row_group
    chunk, flast = _t_binary(flast, 6, b"lt-logs (lateralus)")
    footer += chunk + b"\x00"

    return bytes(body) + footer + struct.pack("<i", len(footer)) + b"PAR1"


def parquet_footer(data: bytes) -> dict:
    """Decode the footer enough to verify framing/metadata in tests."""
    if len(data) < 12 or data[:4] != b"PAR1" or data[-4:] != b"PAR1":
        raise ValueError("not a Parquet file (bad PAR1 magic)")
    footer_len = struct.unpack("<i", data[-8:-4])[0]
    footer = data[len(data) - 8 - footer_len:len(data) - 8]
    if len(footer) != footer_len:
        raise ValueError("truncated Parquet footer")
    return {"footer_len": footer_len, "footer": footer,
            "body_len": len(data) - 8 - footer_len}


# --- ChaCha20-Poly1305 AEAD (stdlib/chacha20.ltl + poly1305.ltl) -------

def _rotl32(v, r):
    v &= 0xFFFFFFFF
    return ((v << r) | (v >> (32 - r))) & 0xFFFFFFFF


def _quarter_round(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & 0xFFFFFFFF
    s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & 0xFFFFFFFF
    s[b] = _rotl32(s[b] ^ s[c], 7)


def chacha20_block(key: bytes, nonce: bytes, counter: int) -> bytes:
    constants = b"expand 32-byte k"
    state = list(struct.unpack("<4I", constants)
                 + struct.unpack("<8I", key)
                 + (counter & 0xFFFFFFFF,)
                 + struct.unpack("<3I", nonce))
    working = state[:]
    for _ in range(10):
        _quarter_round(working, 0, 4, 8, 12)
        _quarter_round(working, 1, 5, 9, 13)
        _quarter_round(working, 2, 6, 10, 14)
        _quarter_round(working, 3, 7, 11, 15)
        _quarter_round(working, 0, 5, 10, 15)
        _quarter_round(working, 1, 6, 11, 12)
        _quarter_round(working, 2, 7, 8, 13)
        _quarter_round(working, 3, 4, 9, 14)
    return struct.pack("<16I", *[((w + s) & 0xFFFFFFFF)
                                 for w, s in zip(working, state)])


def chacha20_xor(key: bytes, nonce: bytes, counter: int, data: bytes) -> bytes:
    out = bytearray()
    for offset in range(0, len(data), 64):
        keystream = chacha20_block(key, nonce, counter)
        counter += 1
        chunk = data[offset:offset + 64]
        out.extend(b ^ k for b, k in zip(chunk, keystream))
    return bytes(out)


def poly1305_mac(key: bytes, msg: bytes) -> bytes:
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:], "little")
    prime = (1 << 130) - 5
    acc = 0
    for offset in range(0, len(msg), 16):
        block = msg[offset:offset + 16]
        acc = ((acc + int.from_bytes(block, "little")
                + (1 << (8 * len(block)))) * r) % prime
    return ((acc + s) % (1 << 128)).to_bytes(16, "little")


def _pad16(data: bytes) -> bytes:
    return b"" if len(data) % 16 == 0 else b"\x00" * (16 - len(data) % 16)


def aead_encrypt(key: bytes, nonce: bytes, plaintext: bytes,
                 aad: bytes = b"") -> tuple[bytes, bytes]:
    """RFC 8439 ChaCha20-Poly1305 AEAD. Returns (ciphertext, tag)."""
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("ChaCha20-Poly1305 needs a 32-byte key, 12-byte nonce")
    poly_key = chacha20_block(key, nonce, 0)[:32]
    ciphertext = chacha20_xor(key, nonce, 1, plaintext)
    mac_data = (aad + _pad16(aad) + ciphertext + _pad16(ciphertext)
                + struct.pack("<Q", len(aad))
                + struct.pack("<Q", len(ciphertext)))
    return ciphertext, poly1305_mac(poly_key, mac_data)


def aead_decrypt(key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes,
                 aad: bytes = b"") -> bytes:
    poly_key = chacha20_block(key, nonce, 0)[:32]
    mac_data = (aad + _pad16(aad) + ciphertext + _pad16(ciphertext)
                + struct.pack("<Q", len(aad))
                + struct.pack("<Q", len(ciphertext)))
    expected = poly1305_mac(poly_key, mac_data)
    diff = 0
    for a, b in zip(expected, tag):
        diff |= a ^ b
    if diff or len(tag) != 16:
        raise ValueError("ChaCha20-Poly1305 tag verification failed")
    return chacha20_xor(key, nonce, 1, ciphertext)


ENVELOPE_MAGIC = b"LTLE1"


def seal(key: bytes, payload: bytes, nonce: bytes | None = None) -> bytes:
    nonce = nonce if nonce is not None else os.urandom(12)
    ciphertext, tag = aead_encrypt(key, nonce, payload)
    return ENVELOPE_MAGIC + nonce + ciphertext + tag


def unseal(key: bytes, envelope: bytes) -> bytes:
    if not envelope.startswith(ENVELOPE_MAGIC) or len(envelope) < 5 + 12 + 16:
        raise ValueError("not an LTLE1 envelope")
    nonce = envelope[5:17]
    return aead_decrypt(key, nonce, envelope[17:-16], envelope[-16:])


def parse_key(text: str) -> bytes:
    """--key is 64 hex chars; anything else is hashed, never truncated."""
    text = text.strip()
    if re.fullmatch(r"[0-9a-fA-F]{64}", text):
        return bytes.fromhex(text)
    return hashlib.sha256(text.encode("utf-8")).digest()


# --- CLI ---------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="lt_logs", description="Filter stdin logs into 1-minute rollups")
    parser.add_argument("--filter", default="",
                        help="DSL: field=value, field~=regex, re:…, ac:a,b")
    parser.add_argument("--format", default="jsonl.gz",
                        choices=["jsonl", "jsonl.gz", "parquet"])
    parser.add_argument("--key", default=None,
                        help="ChaCha20-Poly1305 key (64 hex chars)")
    parser.add_argument("--nonce", default=None,
                        help="12-byte nonce as 24 hex chars (tests only; "
                             "default is random per run)")
    parser.add_argument("--window", type=int, default=60,
                        help="Rollup window in seconds (default 60)")
    parser.add_argument("--out", default=None, help="Output file (default stdout)")
    args = parser.parse_args(argv)

    rollups = process(sys.stdin, dsl=args.filter,
                      window_seconds=args.window)
    if args.format == "parquet":
        payload = emit_parquet(rollups)
    else:
        payload = emit_jsonl(rollups, compress=args.format == "jsonl.gz")
    if args.key:
        nonce = bytes.fromhex(args.nonce) if args.nonce else None
        payload = seal(parse_key(args.key), payload, nonce=nonce)
    if args.out:
        with open(args.out, "wb") as fh:
            fh.write(payload)
    else:
        sys.stdout.buffer.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
