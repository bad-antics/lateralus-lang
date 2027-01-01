import json
import subprocess
import sys

from lateralus_lang import bench


def test_optimizer_benchmark_cli_reports_all_levels():
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang.bench", "-s", "optimizer", "-n", "3", "--json"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    suite = json.loads(result.stdout)["optimizer"]
    assert [row["name"] for row in suite["benchmarks"]] == [
        "Optimize O1", "Optimize O2", "Optimize O3"
    ]
    assert all(row["iterations"] == 3 for row in suite["benchmarks"])


def test_selected_failing_benchmark_exits_nonzero(monkeypatch, capsys):
    def fail(_iterations):
        raise RuntimeError("test failure")

    monkeypatch.setitem(bench.SUITES, "optimizer", fail)
    monkeypatch.setattr(sys, "argv", ["lateralus-bench", "-s", "optimizer", "--json"])
    assert bench.main() == 1
    assert json.loads(capsys.readouterr().out)["optimizer"]["benchmarks"] == []
