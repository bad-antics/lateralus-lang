import subprocess
import sys

import pytest


@pytest.mark.parametrize("entry", [("lateralus_lang", "fmt"), ("lateralus_lang.formatter",)])
def test_formatter_ignores_matching_directories(tmp_path, entry):
    directory = tmp_path / "cache.ltl"
    directory.mkdir()
    source = directory / "source.ltl"
    source.write_text("  // test\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", *entry, "--check", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "Would reformat:" in result.stdout and "source.ltl" in result.stdout
    assert not result.stderr
    assert source.read_text(encoding="utf-8") == "  // test\n"
