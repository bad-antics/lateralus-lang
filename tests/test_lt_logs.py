"""End-to-end tests for apps/lt_logs.ltl ([bounty] lt-logs-shipper).

Runs the real CLI exactly as a user would (`lateralus run ...`) with
piped stdin, and validates the outputs with independent readers
(python-lz4 for the compressed JSON lines, pyarrow for Parquet,
cryptography for the ChaCha20-Poly1305 seal).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP = PROJECT_ROOT / "apps" / "lt_logs.ltl"
KEY = "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"

SAMPLE = (
    'ts=2026-11-30T10:00:01Z level=error service=api msg="db timeout"\n'
    'ts=2026-11-30T10:00:02Z level=info service=web msg="ok"\n'
    '{"ts":"2026-11-30T10:00:03Z","level":"error","service":"api","msg":"boom"}\n'
    '<34>1 2026-11-30T10:00:04Z myhost myapp 123 msg1 - hello syslog\n'
)

MULTI = (
    'ts=2026-11-30T10:00:30Z level=info msg="a"\n'
    'ts=2026-11-30T10:02:15Z level=error msg="b"\n'
    'ts=2026-11-30T10:01:05Z level=warn msg="c"\n'
    'not a log line at all, just text\n'
)


def run_cli(*argv, stdin_text="", cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(APP), *argv],
        input=stdin_text, text=True, capture_output=True,
        cwd=str(cwd or PROJECT_ROOT), timeout=120,
    )


def test_selftest_passes():
    proc = run_cli("selftest")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "pass=45 fail=0" in proc.stdout


def test_help():
    proc = run_cli("--help")
    assert proc.returncode == 0
    assert "lt-logs" in proc.stdout and "--filter" in proc.stdout


def test_stdout_mode_all_formats():
    proc = run_cli("--out", "-", stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(x) for x in proc.stdout.strip().splitlines()]
    assert len(lines) == 4
    assert [r["level"] for r in lines] == ["error", "info", "error", "crit"]
    assert [r["format"] for r in lines] == ["logfmt", "logfmt", "json", "syslog"]
    assert lines[0]["fields"] == {"service": "api"}
    assert lines[3]["fields"]["host"] == "myhost"
    assert "4 lines read, 4 matched" in proc.stderr
    assert '"records":4' in proc.stderr


def test_filter_level_error():
    proc = run_cli("--out", "-", "--filter", "level=error", stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(x) for x in proc.stdout.strip().splitlines()]
    assert len(lines) == 2
    assert all(r["level"] == "error" for r in lines)


def test_filter_regex_and_has():
    proc = run_cli("--out", "-", "--filter", 'msg~"time(d)?out"',
                   stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(x) for x in proc.stdout.strip().splitlines()]
    assert len(lines) == 1 and lines[0]["msg"] == "db timeout"
    proc = run_cli("--out", "-", "--filter", "has(timeout)",
                   stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    assert len(proc.stdout.strip().splitlines()) == 1


def test_filter_bad_expression_rejected():
    proc = run_cli("--filter", "level==", stdin_text=SAMPLE)
    assert proc.returncode == 2
    assert "bad --filter" in proc.stderr


def test_jsonl_file_and_cat_roundtrip(tmp_path):
    proc = run_cli("--out", str(tmp_path), stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    files = list(tmp_path.glob("*.jsonl.lz4"))
    assert len(files) == 1
    summary = json.loads(proc.stdout.strip().splitlines()[0])
    assert summary["records"] == 4 and summary["file"] == files[0].name
    # python-lz4 reads the block format our stdlib/lz4.ltl writes.
    lz4_block = pytest.importorskip("lz4.block")
    plain = lz4_block.decompress(files[0].read_bytes(),
                                 uncompressed_size=100_000).decode()
    assert len(plain.strip().splitlines()) == 4
    assert json.loads(plain.splitlines()[0])["msg"] == "db timeout"
    # ... and so does `lt-logs cat`.
    cat = run_cli("cat", str(files[0]))
    assert cat.returncode == 0, cat.stderr
    assert cat.stdout == plain


def test_multi_window_files_sorted(tmp_path):
    proc = run_cli("--out", str(tmp_path), stdin_text=MULTI)
    assert proc.returncode == 0, proc.stderr
    files = sorted(tmp_path.glob("*.jsonl.lz4"))
    assert len(files) == 3
    assert files[0].name.startswith("lt-logs-20261130T100000Z-")
    assert files[1].name.startswith("lt-logs-20261130T100100Z-")
    assert files[2].name.startswith("lt-logs-20261130T100200Z-")
    assert "4 lines read, 3 matched, 1 skipped" in proc.stderr


def test_parquet_valid_for_pyarrow(tmp_path):
    pq = pytest.importorskip("pyarrow.parquet")
    proc = run_cli("--format", "parquet", "--out", str(tmp_path),
                   stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    files = list(tmp_path.glob("*.parquet"))
    assert len(files) == 1
    table = pq.read_table(str(files[0]))
    assert table.num_rows == 4
    assert table.column_names == ["ts", "level", "msg", "format", "fields"]
    rows = table.to_pylist()
    assert [r["level"] for r in rows] == ["error", "info", "error", "crit"]
    assert rows[0]["msg"] == "db timeout"
    assert json.loads(rows[3]["fields"])["host"] == "myhost"


def test_sealed_roundtrip_and_interop(tmp_path):
    aead = pytest.importorskip("cryptography.hazmat.primitives.ciphers.aead")
    lz4_block = pytest.importorskip("lz4.block")
    proc = run_cli("--key", KEY, "--out", str(tmp_path), stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    files = list(tmp_path.glob("*.jsonl.lz4.enc"))
    assert len(files) == 1
    sealed = files[0].read_bytes()
    assert sealed[:5] == b"LTLE\x01"
    # The seal is real RFC 8439 AEAD: Python's cryptography opens it.
    key = bytes.fromhex(KEY)
    nonce, rest = sealed[5:17], sealed[17:]
    inner = aead.ChaCha20Poly1305(key).decrypt(nonce, rest, sealed[:5])
    plain = lz4_block.decompress(inner, uncompressed_size=100_000).decode()
    assert len(plain.strip().splitlines()) == 4
    # ... and `lt-logs cat --key` / `decrypt` agree.
    cat = run_cli("cat", "--key", KEY, str(files[0]))
    assert cat.returncode == 0, cat.stderr
    assert cat.stdout == plain
    # decrypt emits the raw inner bytes (an LZ4 block): binary mode.
    dec = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(APP),
         "decrypt", "--key", KEY, str(files[0])],
        capture_output=True, cwd=str(PROJECT_ROOT), timeout=120)
    assert dec.returncode == 0, dec.stderr
    assert dec.stdout == inner
    # Wrong key / tampered file must fail.
    wrong = "ff" + KEY[2:]
    bad = run_cli("cat", "--key", wrong, str(files[0]))
    assert bad.returncode != 0
    tampered = tmp_path / "tampered.enc"
    raw = bytearray(sealed)
    raw[20] ^= 1
    tampered.write_bytes(bytes(raw))
    bad2 = run_cli("cat", "--key", KEY, str(tampered))
    assert bad2.returncode != 0


def test_key_from_file(tmp_path):
    key_file = tmp_path / "key.txt"
    key_file.write_text(KEY + "\n")
    out = tmp_path / "out"
    out.mkdir()
    proc = run_cli("--key", f"@{key_file}", "--out", str(out),
                   stdin_text=SAMPLE)
    assert proc.returncode == 0, proc.stderr
    assert len(list(out.glob("*.enc"))) == 1


def test_empty_input_produces_no_rollups(tmp_path):
    proc = run_cli("--out", str(tmp_path), stdin_text="")
    assert proc.returncode == 0
    assert list(tmp_path.iterdir()) == []
    assert "0 lines read, 0 matched, 0 skipped, 0 rollups written" in proc.stderr


def test_c_backend_transpiles():
    from lateralus_lang.compiler import Compiler, Target
    result = Compiler().compile_file(str(APP), target=Target.C)
    assert result.ok, [str(e) for e in result.errors]
    assert result.c_src and len(result.c_src) > 10_000
