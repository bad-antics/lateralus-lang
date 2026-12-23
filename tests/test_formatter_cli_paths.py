import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "command", [("lateralus_lang", "fmt"), ("lateralus_lang.formatter",)]
)
def test_explicit_file_matches_directory_discovery(tmp_path, command):
    source = tmp_path / "demo.LTL"
    source.write_text("  // test\n", encoding="utf-8")

    def check(path):
        return subprocess.run(
            [sys.executable, "-m", *command, "--check", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )

    explicit = check(source)
    directory = check(tmp_path)
    assert ("Would reformat" in explicit.stdout) == ("Would reformat" in directory.stdout)
    assert explicit.returncode == directory.returncode
    assert source.read_text(encoding="utf-8") == "  // test\n"
