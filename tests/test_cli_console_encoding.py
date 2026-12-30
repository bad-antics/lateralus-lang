"""
tests/test_cli_console_encoding.py -- CLI must not crash when stdout uses a
legacy (non-UTF-8) code page such as Windows cp1252 / cp936.

Regression: `lateralus check FILE` printed a U+2713 check mark unconditionally
and died with UnicodeEncodeError ('gbk' codec can't encode character '\u2713')
on a Chinese-locale Windows console.
"""
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

SAMPLE = """fn main() {
    let x = 1 + 1
}
"""


def _run_with_encoding(encoding, *args, cwd=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = encoding
    env.pop("PYTHONUTF8", None)
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", *args],
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        env=env,
        cwd=cwd or str(PROJECT_ROOT),
        timeout=120,
    )


def test_check_succeeds_under_gbk(tmp_path):
    """`check` on a valid file must exit 0 even if stdout is a GBK pipe."""
    src = tmp_path / "ok.ltl"
    src.write_text(SAMPLE, encoding="utf-8")
    r = _run_with_encoding("gbk", "check", str(src))
    assert r.returncode == 0, r.stderr
    assert "OK" in r.stdout


def test_check_reports_errors_under_gbk(tmp_path):
    """A failing check still reports errors, rather than crashing in print()."""
    src = tmp_path / "bad.ltl"
    src.write_text("fn main() { let x = }\n", encoding="utf-8")
    r = _run_with_encoding("gbk", "check", str(src))
    assert r.returncode == 1
    assert "UnicodeEncodeError" not in r.stderr


def test_check_succeeds_under_ascii(tmp_path):
    """Cp1252/ASCII stdout is just as fragile - must not raise either."""
    src = tmp_path / "ok.ltl"
    src.write_text(SAMPLE, encoding="utf-8")
    r = _run_with_encoding("ascii", "check", str(src))
    assert r.returncode == 0, r.stderr
    assert "OK" in r.stdout
