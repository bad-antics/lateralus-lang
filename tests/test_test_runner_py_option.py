import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_py_option_rejects_unsupported_mode():
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang.test_runner", "--py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "--py is not supported" in result.stderr
