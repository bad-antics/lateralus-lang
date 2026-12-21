"""Tests for the reconstructed transit bunching reference and Lateralus port.

The Python reference is a reconstruction based on the metrics published in
issue #2043 (the original source was not provided). These tests check
self-consistency between the reconstruction and the Lateralus port and
reproduction of the issue-published values.
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLE_DIR = REPO_ROOT / "examples" / "transit_bunching"
REF_PATH = EXAMPLE_DIR / "transit_bunching.py"
LTL_PATH = EXAMPLE_DIR / "transit_bunching.ltl"
DATA_REL = Path("examples") / "transit_bunching" / "data" / "arrivals_seed42.txt"


def _load_reference():
    spec = importlib.util.spec_from_file_location("transit_bunching_ref", REF_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("transit_bunching_ref", module)
    spec.loader.exec_module(module)
    return module


ref = _load_reference()


def _env_with_repo() -> dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + existing if existing else "")
    return env


def _write_fixture(base: Path, arrivals: list[int]) -> Path:
    path = base / DATA_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{t}\n" for t in arrivals), encoding="utf-8")
    return path


def _run_lateralus_example(cwd: Path) -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(LTL_PATH)],
        cwd=str(cwd),
        env=_env_with_repo(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    assert len(lines) == 1, proc.stdout
    return lines[0]


class TestPythonReference:
    def test_regression_baseline(self):
        arrivals = ref.generate_arrivals()
        assert len(arrivals) == 100_001
        metrics = ref.analyze_arrivals(arrivals, 600)
        assert metrics == ref.TransitMetrics(25117, 7, 400535)
        assert ref.format_metrics(metrics) == (
            "short_gaps=25117 longest_run=7 mean_wait_ms=400535"
        )

    def test_dataset_invariants(self):
        arrivals = ref.generate_arrivals()
        assert arrivals[0] == 0
        assert arrivals[-1] == 60_025_825
        gaps = [arrivals[i] - arrivals[i - 1] for i in range(1, len(arrivals))]
        assert len(gaps) == 100_000
        assert sum(1 for g in gaps if g == 0) == 77
        assert sum(1 for g in gaps if g == 300) == 80
        assert ref.parse_metrics(ref.format_metrics(ref.analyze_arrivals(arrivals))) == (
            ref.TransitMetrics(25117, 7, 400535)
        )

    def test_simultaneous_arrivals(self):
        metrics = ref.analyze_arrivals([0, 600, 600, 600, 1200], 600)
        assert metrics == ref.TransitMetrics(2, 2, 300000)

    def test_exact_half_headway_is_not_short(self):
        metrics = ref.analyze_arrivals([0, 300, 600, 900], 600)
        assert metrics == ref.TransitMetrics(0, 0, 150000)

    def test_threshold_boundary_299_300_301(self):
        metrics = ref.analyze_arrivals([0, 299, 599, 899], 600)
        assert metrics == ref.TransitMetrics(1, 1, 149833)
        only_300 = ref.analyze_arrivals([0, 300, 900], 600)
        assert only_300.short_gaps == 0
        assert only_300.longest_run == 0
        gap_301 = ref.analyze_arrivals([0, 301, 1202], 600)
        assert gap_301.short_gaps == 0
        assert gap_301.longest_run == 0

    def test_unsorted_input_matches_sorted(self):
        ordered = [0, 150, 900, 900, 1200, 1200, 1200, 2000, 5000]
        shuffled = list(ordered)
        random.Random(7).shuffle(shuffled)
        assert shuffled != ordered
        assert ref.analyze_arrivals(shuffled, 600) == ref.analyze_arrivals(ordered, 600)
        # Explicit fixture: sorted gaps are 300, 0, 300, 300 -> one short gap.
        unsorted = ref.analyze_arrivals([900, 0, 600, 300, 300], 600)
        assert unsorted == ref.TransitMetrics(1, 1, 150000)

    def test_small_wait_calculation(self):
        metrics = ref.analyze_arrivals([0, 100, 400], 600)
        assert metrics == ref.TransitMetrics(1, 1, 125000)

    def test_degenerate_inputs(self):
        assert ref.analyze_arrivals([], 600) == ref.TransitMetrics(0, 0, 0)
        assert ref.analyze_arrivals([42], 600) == ref.TransitMetrics(0, 0, 0)
        assert ref.analyze_arrivals([7, 7, 7], 600) == ref.TransitMetrics(2, 2, 0)

    def test_cli_generate_and_input(self, tmp_path):
        data = tmp_path / "arrivals.txt"
        gen = subprocess.run(
            [
                sys.executable,
                str(REF_PATH),
                "--generate",
                str(data),
                "--gaps",
                "100000",
                "--seed",
                "42",
                "--interval",
                "600",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert gen.returncode == 0, gen.stderr
        assert gen.stdout.strip() == (
            "short_gaps=25117 longest_run=7 mean_wait_ms=400535"
        )
        assert len(data.read_text(encoding="utf-8").splitlines()) == 100_001
        run = subprocess.run(
            [
                sys.executable,
                str(REF_PATH),
                "--input",
                str(data),
                "--interval",
                "600",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert run.returncode == 0, run.stderr
        assert run.stdout.strip() == gen.stdout.strip()


class TestLateralusPort:
    @pytest.mark.parametrize(
        "arrivals",
        [
            [0, 600, 600, 600, 1200],  # simultaneous arrivals
            [0, 300, 600, 900],        # exact half-headway
            [900, 0, 600, 300, 300],   # unsorted input
            [0, 100, 400],             # small wait calculation
            [],                        # degenerate empty input
            [7, 7, 7],                 # zero span
        ],
    )
    def test_fixtures_match_python_reference(self, tmp_path, arrivals):
        _write_fixture(tmp_path, arrivals)
        actual = _run_lateralus_example(tmp_path)
        expected = ref.format_metrics(ref.analyze_arrivals(arrivals, 600))
        assert actual == expected

    def test_regression_baseline_full_dataset(self, tmp_path):
        arrivals = ref.generate_arrivals()
        _write_fixture(tmp_path, arrivals)
        actual = _run_lateralus_example(tmp_path)
        assert actual == "short_gaps=25117 longest_run=7 mean_wait_ms=400535"

    def test_benchmark_smoke(self, tmp_path):
        proc = subprocess.run(
            [
                sys.executable,
                str(EXAMPLE_DIR / "benchmark.py"),
                "--iterations",
                "1",
                "--warmup",
                "0",
                "--output-dir",
                str(tmp_path),
            ],
            cwd=str(REPO_ROOT),
            env=_env_with_repo(),
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert proc.returncode == 0, proc.stderr
        results = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
        assert results["correctness"]["match"] is True
        assert results["correctness"]["published_baseline_reproduced"] is True
        assert results["correctness"]["regression_baseline"] is True
        assert len(results["backends"]["python"]["samples_s"]) == 1
        assert len(results["backends"]["lateralus"]["samples_s"]) == 1
        assert results["backends"]["lateralus"]["execution_path"] == "python_transpiled_program"
        assert results["meta"]["measurement_order"] == [["python", "lateralus"]]
        assert results["meta"]["compile_seconds"] >= 0.0
        md_text = (tmp_path / "results.md").read_text(encoding="utf-8")
        assert "Compilation" in md_text
        assert "Python-transpiled" in md_text
        assert "reconstructed" in md_text.lower()
