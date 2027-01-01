import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def test_cross_language_report_is_utf8_in_an_ascii_locale(tmp_path):
    benchmark = Path(__file__).resolve().parents[1] / "benchmarks"
    script = tmp_path / "run_benchmarks.py"
    shutil.copyfile(benchmark / script.name, script)
    shutil.copytree(benchmark / "reference", tmp_path / "reference")
    env = dict(os.environ, LC_ALL="C", PYTHONCOERCECLOCALE="0")
    result = subprocess.run(
        [
            sys.executable, "-X", "utf8=0", str(script),
            "--backends", "python", "--filter", "fib", "--iters", "1", "--warmup", "0",
        ],
        capture_output=True, text=True, cwd=tmp_path, env=env, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = (tmp_path / "results" / "results.md").read_text(encoding="utf-8")
    assert " · Node " in report
    assert "| fib | — | — |" in report
    timings = json.loads((tmp_path / "results" / "results.json").read_text(encoding="utf-8"))
    assert "median" in timings["benchmarks"]["fib"]["python"]
