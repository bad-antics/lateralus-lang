"""Run the radio photon tutorial against the repository's science module."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def test_radio_photon_example() -> None:
    """Compile science.ltl, then run the example and its pinned assertions."""
    cli = [sys.executable, "-m", "lateralus_lang"]
    with TemporaryDirectory() as modules:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=os.pathsep.join((modules, str(ROOT))))
        subprocess.run(
            [*cli, "py", "stdlib/science.ltl", "-o", str(Path(modules) / "ltl_science.py")],
            cwd=ROOT, env=env, check=True,
        )
        result = subprocess.run(
            [*cli, "run", "examples/radio_photon.ltl"], cwd=ROOT, env=env,
            stdout=subprocess.PIPE, text=True, encoding="utf-8", check=True,
        )
        print(result.stdout, end="")
        assert "299.792458 m -> " in result.stdout
        assert "149.896229 m -> " in result.stdout


if __name__ == "__main__":
    test_radio_photon_example()
