"""
Tests for lt-logs-shipper (apps/lt_logs.ltl + reference implementation).

The reference module (tests/lt_logs_reference.py) is the executable
specification; the .ltl file is additionally compiled with the
in-tree compiler (Python target) and run on the same sample input,
because the C target cannot compile it yet — see
apps/lt_logs.README.md for the verified blockers.  Nothing here
asserts that a native binary works.
"""
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import lt_logs_reference as ref  # noqa: E402

SAMPLE = [
    'ts=2026-04-24T12:00:01Z level=info service=api msg="request ok" user=42',
    '{"ts":"2026-04-24T12:00:30Z","level":"error","service":"api",'
    '"msg":"db timeout","dur_ms":5000}',
    '<134>1 2026-04-24T12:01:05Z host1 auth 123 ID47 '
    '[exampleSDID@32473 iut="3" eventSource="App"] token invalid',
    'ts=2026-04-24T12:01:40Z level=warn service=web msg="slow query"',
    'level=error service=api msg="no timestamp"',
]


class TestParsers:
    def test_logfmt_quoted_and_bare(self):
        fields = ref.parse_line('level=warn msg="slow \\"query\\"" bare user=7')
        assert fields["level"] == "warn"
        assert fields["msg"] == 'slow "query"'
        assert fields["bare"] == ""
        assert fields["user"] == "7"
        assert fields["_format"] == "logfmt"

    def test_json_flat_and_nested(self):
        fields = ref.parse_line(
            '{"level":"error","ctx":{"user":42},"tags":["a","b"],"ok":true}')
        assert fields["level"] == "error"
        assert fields["ctx.user"] == "42"
        assert json.loads(fields["tags"]) == ["a", "b"]
        assert fields["ok"] == "true"
        assert fields["_format"] == "json"

    def test_syslog_rfc5424(self):
        fields = ref.parse_line(SAMPLE[2])
        assert fields["_format"] == "syslog"
        assert fields["level"] == "info"        # PRI 134 -> severity 6
        assert fields["facility"] == "16"
        assert fields["service"] == "auth"
        assert fields["host"] == "host1"
        assert fields["msg"] == "token invalid"
        assert fields["exampleSDID@32473.iut"] == "3"
        assert fields["exampleSDID@32473.eventSource"] == "App"

    def test_syslog_severity_mapping(self):
        for pri, level in [(0, "fatal"), (3, "error"), (4, "warn"),
                           (6, "info"), (7, "debug")]:
            line = f"<{pri}>1 2026-04-24T12:00:00Z h app 1 - - msg"
            assert ref.parse_line(line)["level"] == level


class TestFilterDsl:
    def test_field_equals_and_not_equals(self):
        assert len(ref.process(SAMPLE, "level=error")) >= 1
        rollups = ref.process(SAMPLE, "level=error")
        assert sum(r["count"] for r in rollups) == 2
        rollups = ref.process(SAMPLE, "level!=info AND service=api")
        assert sum(r["count"] for r in rollups) == 2

    def test_field_regex_and_line_regex(self):
        assert sum(r["count"] for r in
                   ref.process(SAMPLE, r"msg~=db.*timeout")) == 1
        assert sum(r["count"] for r in
                   ref.process(SAMPLE, "re:timeout|token")) == 2

    def test_aho_corasick_filter(self):
        rollups = ref.process(SAMPLE, "ac:timeout,token,panic")
        assert sum(r["count"] for r in rollups) == 2

    def test_not_and_substring(self):
        rollups = ref.process(SAMPLE, "NOT level=info")
        assert sum(r["count"] for r in rollups) == 3
        assert sum(r["count"] for r in ref.process(SAMPLE, "timeout")) == 1

    def test_aho_corasick_automaton(self):
        automaton = ref.AhoCorasick(["he", "she", "his", "hers"])
        hits = automaton.find_all("ushers")
        assert sorted(pid for pid, _ in hits) == [0, 1, 3]
        assert automaton.contains_any("this is hers")
        assert not automaton.contains_any("zzz")


class TestRollupsAndOutput:
    def test_minute_rollups(self):
        rollups = ref.process(SAMPLE)
        windows = [r["window_start"] for r in rollups]
        assert windows == ["2026-04-24T12:00:00Z",
                           "2026-04-24T12:01:00Z", "unknown"]
        assert rollups[0]["count"] == 2
        assert rollups[0]["by_level"] == {"error": 1, "info": 1}
        assert rollups[0]["by_service"] == {"api": 2}
        assert rollups[1]["by_service"] == {"auth": 1, "web": 1}

    def test_epoch_timestamp_window(self):
        fields = {"ts": "1777032001", "level": "info"}  # 2026-04-24T12:00:01Z-ish
        assert ref.window_start(fields).endswith(":00Z")
        assert ref.window_start({"ts": "not-a-time"}) == "unknown"
        assert ref.window_start({}) == "unknown"

    def test_jsonl_gzip_round_trip_and_reproducible(self):
        rollups = ref.process(SAMPLE)
        blob = ref.emit_jsonl(rollups, compress=True)
        assert blob == ref.emit_jsonl(rollups, compress=True)
        lines = gzip.decompress(blob).decode().strip().splitlines()
        assert [json.loads(line)["count"] for line in lines] == [2, 2, 1]

    def test_parquet_framing_and_footer(self):
        rollups = ref.process(SAMPLE)
        blob = ref.emit_parquet(rollups)
        assert blob[:4] == b"PAR1" and blob[-4:] == b"PAR1"
        footer = ref.parquet_footer(blob)
        assert footer["footer_len"] > 0
        assert b"window_start" in footer["footer"]
        assert b"lt-logs" in footer["footer"]
        # Empty input still produces a valid framed file.
        empty = ref.emit_parquet([])
        assert empty[:4] == empty[-4:] == b"PAR1"


class TestChaCha20Poly1305:
    def test_rfc8439_aead_vector(self):
        key = bytes.fromhex(
            "808182838485868788898a8b8c8d8e8f"
            "909192939495969798999a9b9c9d9e9f")
        nonce = bytes.fromhex("070000004041424344454647")
        aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
        plaintext = (b"Ladies and Gentlemen of the class of '99: If I could "
                     b"offer you only one tip for the future, sunscreen "
                     b"would be it.")
        ciphertext, tag = ref.aead_encrypt(key, nonce, plaintext, aad)
        assert ciphertext.hex().startswith("d31a8d34648e60db7b86afbc53ef7ec2")
        assert tag.hex() == "1ae10b594f09e26a7e902ecbd0600691"
        assert ref.aead_decrypt(key, nonce, ciphertext, tag, aad) == plaintext

    def test_poly1305_vector(self):
        key = bytes.fromhex(
            "85d6be7857556d337f4452fe42d506a8"
            "0103808afb0db2fd4abff6af4149f51b")
        tag = ref.poly1305_mac(key, b"Cryptographic Forum Research Group")
        assert tag.hex() == "a8061dc1305136c6c22b8baf0c0127a9"

    def test_seal_unseal_and_tamper(self):
        key = ref.parse_key("11" * 32)
        envelope = ref.seal(key, b"rollup-bytes", nonce=b"\x01" * 12)
        assert envelope.startswith(b"LTLE1")
        assert ref.unseal(key, envelope) == b"rollup-bytes"
        tampered = envelope[:-1] + bytes([envelope[-1] ^ 1])
        with pytest.raises(ValueError, match="tag verification"):
            ref.unseal(key, tampered)

    def test_cli_end_to_end(self, tmp_path):
        out = tmp_path / "rollups.jsonl.gz"
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "lt_logs_reference.py"),
             "--filter", "level!=info", "--key", "22" * 32,
             "--nonce", "00" * 12, "--out", str(out)],
            input="\n".join(SAMPLE), capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
        payload = ref.unseal(ref.parse_key("22" * 32), out.read_bytes())
        lines = gzip.decompress(payload).decode().strip().splitlines()
        assert sum(json.loads(line)["count"] for line in lines) == 3


class TestLateralusSource:
    """The .ltl file itself, compiled and run on the Python target."""

    def _run_ltl(self, tmp_path, replacements):
        compiler = pytest.importorskip("lateralus_lang.compiler")
        source = (Path(__file__).parent.parent
                  / "apps" / "lt_logs.ltl").read_text()
        for old, new in replacements:
            assert old in source
            source = source.replace(old, new)
        result = compiler.Compiler().compile_source(
            source, target=compiler.Target.PYTHON, filename="lt_logs.ltl")
        assert result.ok, [str(e) for e in result.errors]
        script = tmp_path / "lt_logs_compiled.py"
        script.write_text(getattr(result, "code", "") or result.python_src)
        env = dict(os.environ)
        proc = subprocess.run(
            [sys.executable, str(script)], input="\n".join(SAMPLE[:4]) + "\n",
            capture_output=True, text=True, timeout=60, env=env)
        assert proc.returncode == 0, proc.stderr
        return proc.stdout.strip()

    def test_ltl_jsonl_rollups_match_reference(self, tmp_path):
        out = self._run_ltl(tmp_path, [
            ('let CONFIG_FORMAT = "jsonl.gz"', 'let CONFIG_FORMAT = "jsonl"')])
        rollups = [json.loads(line) for line in out.splitlines()]
        assert [r["window_start"] for r in rollups] == [
            "2026-04-24T12:00:00Z", "2026-04-24T12:01:00Z"]
        assert [r["count"] for r in rollups] == [2, 2]
        assert rollups[0]["by_service"] == {"api": 2}

    def test_ltl_gzip_and_parquet_hex(self, tmp_path):
        out = self._run_ltl(tmp_path, [])
        lines = gzip.decompress(bytes.fromhex(out)).decode().strip().splitlines()
        assert len(lines) == 2
        out = self._run_ltl(tmp_path, [
            ('let CONFIG_FORMAT = "jsonl.gz"', 'let CONFIG_FORMAT = "parquet"')])
        blob = bytes.fromhex(out)
        assert blob[:4] == blob[-4:] == b"PAR1"
        assert ref.parquet_footer(blob)["footer_len"] > 0

    def test_ltl_sealed_envelope_unseals_in_reference(self, tmp_path):
        out = self._run_ltl(tmp_path, [
            ('let CONFIG_KEY_HEX = ""',
             'let CONFIG_KEY_HEX = "' + "11" * 32 + '"')])
        payload = ref.unseal(bytes.fromhex("11" * 32), bytes.fromhex(out))
        assert gzip.decompress(payload).decode().count("window_start") == 2

    def test_ltl_filter_dsl(self, tmp_path):
        out = self._run_ltl(tmp_path, [
            ('let CONFIG_FILTER = ""',
             'let CONFIG_FILTER = "ac:timeout,token"'),
            ('let CONFIG_FORMAT = "jsonl.gz"', 'let CONFIG_FORMAT = "jsonl"')])
        rollups = [json.loads(line) for line in out.splitlines()]
        assert sum(r["count"] for r in rollups) == 2
