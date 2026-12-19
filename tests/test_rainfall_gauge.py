"""Tests for the rainfall gauge Python reference and Lateralus port."""
import importlib.util
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAIN_DIR = PROJECT_ROOT / "examples" / "rainfall_gauge"
REF_PY = RAIN_DIR / "rainfall_gauge.py"
REF_LTL = RAIN_DIR / "rainfall_gauge.ltl"
BENCH_PY = RAIN_DIR / "benchmark.py"

HAS_GCC = shutil.which("gcc") is not None
CANONICAL_READINGS = [0, 3, 5, 0, 2]
LTL_INPUT_LINE = "let readings = [0, 3, 5, 0, 2]"
LTL_LEN_LINE = "let n = 5"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rain = _load_module("rainfall_gauge_ref_under_test", REF_PY)
bench = _load_module("rainfall_gauge_bench_under_test", BENCH_PY)


def expected_report(total: int, resets: int, storms: list[int]) -> str:
    lines = ["units=tenths_of_a_millimeter"]
    lines += [f"storm_{i}_tenths_mm={storm}" for i, storm in enumerate(storms)]
    lines += [f"total_tenths_mm={total}", f"resets={resets}"]
    return "\n".join(lines) + "\n"


CANONICAL_OUTPUT = expected_report(7, 1, [5, 2])

EDGE_CASES = [
    ([4, 4, 7, 7, 2, 2, 5, 0, 0, 3], 15, 2, [7, 5, 3]),
    ([0, 3, 5, 0, 2, 1, 4], 11, 2, [5, 2, 4]),
    ([3, 5], 5, 0, [5]),
    ([2, 2, 2], 2, 0, [2]),
    ([0, 0, 0], 0, 0, [0]),
    ([5, 2], 7, 1, [5, 2]),
    ([0, 3, 5, 0, 2], 7, 1, [5, 2]),
]


def run_cmd(cmd: list[str], *, cwd: Path | None = None) -> str:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, (
        f"command failed rc={proc.returncode}: {cmd!r}\nSTDOUT:\n{proc.stdout}\n"
        f"STDERR:\n{proc.stderr}"
    )
    return proc.stdout


def compile_ltl(ltl_path: Path, workdir: Path) -> Path:
    c_path = workdir / f"{ltl_path.stem}.c"
    bin_path = workdir / f"{ltl_path.stem}_c"
    run_cmd(
        [sys.executable, "-m", "lateralus_lang", "c", str(ltl_path), "-o", str(c_path)],
        cwd=PROJECT_ROOT,
    )
    run_cmd(["gcc", "-O2", "-std=c99", "-o", str(bin_path), str(c_path), "-lm"])
    return bin_path


def materialize_ltl_variant(readings: list[int], workdir: Path) -> Path:
    """Copy the port with only the input literal and length lines replaced."""
    source = REF_LTL.read_text(encoding="utf-8")
    assert source.count(LTL_INPUT_LINE) == 1
    assert source.count(LTL_LEN_LINE) == 1
    literal = "let readings = [" + ", ".join(str(r) for r in readings) + "]"
    variant = source.replace(LTL_INPUT_LINE, literal).replace(
        LTL_LEN_LINE, f"let n = {len(readings)}"
    )
    path = workdir / "variant.ltl"
    path.write_text(variant, encoding="utf-8")
    return path


def test_reference_is_about_50_lines_and_integer_only():
    source = REF_PY.read_text(encoding="utf-8")
    lines = source.splitlines()
    assert 40 <= len(lines) <= 60, f"expected ~50 lines, got {len(lines)}"
    assert "float" not in source.lower()
    assert "list[int]" in source


def test_reference_sample_total_and_resets():
    assert rain.aggregate(CANONICAL_READINGS) == (7, 1, [5, 2])
    assert rain.format_report(7, 1, [5, 2]) == CANONICAL_OUTPUT.strip("\n")


def test_reference_does_not_mutate_and_returns_plain_ints():
    readings = [4, 4, 7, 7, 2, 2, 5, 0, 0, 3]
    snapshot = list(readings)
    total, resets, storms = rain.aggregate(readings)
    assert readings == snapshot
    assert type(total) is int and type(resets) is int
    assert all(type(storm) is int for storm in storms)


@pytest.mark.parametrize(
    ("readings", "total", "resets", "storms"),
    EDGE_CASES,
    ids=["mixed", "multi-reset", "first-nonzero", "dry", "all-zero", "partial-reset", "sample"],
)
def test_reference_edge_cases(readings, total, resets, storms):
    assert rain.aggregate(readings) == (total, resets, storms)
    cli_out = run_cmd([sys.executable, str(REF_PY), *[str(r) for r in readings]], cwd=PROJECT_ROOT)
    assert cli_out == expected_report(total, resets, storms)


def test_reference_default_cli_output():
    out = run_cmd([sys.executable, str(REF_PY)], cwd=PROJECT_ROOT)
    assert out == CANONICAL_OUTPUT


def test_reference_rejects_negative_readings():
    with pytest.raises(ValueError, match="non-negative"):
        rain.aggregate([0, 3, -1])
    proc = subprocess.run(
        [sys.executable, str(REF_PY), "0", "3", "-1"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 2
    assert proc.stdout == ""
    assert "non-negative" in proc.stderr


def test_lateralus_interpreter_canonical_output():
    out = run_cmd(
        [sys.executable, "-m", "lateralus_lang", "run", str(REF_LTL)], cwd=PROJECT_ROOT
    )
    assert out == CANONICAL_OUTPUT


@pytest.mark.skipif(not HAS_GCC, reason="gcc not installed")
def test_lateralus_compiled_canonical_output(tmp_path):
    bin_path = compile_ltl(REF_LTL, tmp_path)
    assert run_cmd([str(bin_path)]) == CANONICAL_OUTPUT


@pytest.mark.parametrize(
    ("readings", "total", "resets", "storms"),
    EDGE_CASES,
    ids=["mixed", "multi-reset", "first-nonzero", "dry", "all-zero", "partial-reset", "sample"],
)
def test_lateralus_edge_vector_matches_python(readings, total, resets, storms, tmp_path):
    expected = expected_report(total, resets, storms)
    py_out = run_cmd([sys.executable, str(REF_PY), *[str(r) for r in readings]], cwd=PROJECT_ROOT)
    assert py_out == expected

    variant = materialize_ltl_variant(readings, tmp_path)
    interp_out = run_cmd(
        [sys.executable, "-m", "lateralus_lang", "run", str(variant)], cwd=PROJECT_ROOT
    )
    assert interp_out == expected

    if HAS_GCC:
        bin_path = compile_ltl(variant, tmp_path)
        assert run_cmd([str(bin_path)]) == expected


def test_verdict_logic_is_honest_both_directions():
    win = bench.verdict_for(0.050, 0.001)
    assert win["compiled_port_wins"] is True
    assert win["bounty_submission_condition_met"] is True
    assert "NOT" not in win["statement"]

    lose = bench.verdict_for(0.001, 0.050)
    assert lose["compiled_port_wins"] is False
    assert lose["bounty_submission_condition_met"] is False
    assert "NOT" in lose["statement"]


def test_benchmark_small_run_contract(tmp_path):
    out_dir = tmp_path / "results"
    run_cmd(
        [
            sys.executable,
            str(BENCH_PY),
            "--iters",
            "3",
            "--warmup",
            "1",
            "--output-dir",
            str(out_dir),
        ],
        cwd=PROJECT_ROOT,
    )

    json_path = out_dir / "benchmark.json"
    md_path = out_dir / "benchmark.md"
    assert json_path.is_file() and md_path.is_file()
    report = json.loads(json_path.read_text(encoding="utf-8"))

    assert report["input"]["readings"] == CANONICAL_READINGS
    assert report["input"]["units"] == "tenths_of_a_millimeter"
    assert report["outputs_match"] is True
    assert report["methodology"]["warmup_runs"] == 1
    assert report["methodology"]["measured_runs"] == 3
    assert report["methodology"]["compile_in_timer"] is False

    compile_info = report["compile"]
    assert compile_info["excluded_from_timing"] is True
    assert len(compile_info["commands"]) == 2
    assert compile_info["total_seconds"] >= 0

    env = report["environment"]
    for key in ("platform", "machine", "python_version", "gcc_version", "lateralus_version"):
        assert key in env and env[key]

    benchmarks = report["benchmarks"]
    for name in ("python", "lateralus_compiled"):
        entry = benchmarks[name]
        assert len(entry["samples_s"]) == 3
        assert entry["median_s"] == statistics.median(entry["samples_s"])
        assert entry["min_s"] == min(entry["samples_s"])
        assert entry["max_s"] == max(entry["samples_s"])
        assert entry["mean_s"] == statistics.mean(entry["samples_s"])
        assert entry["warmup_runs"] == 1

    py_median = benchmarks["python"]["median_s"]
    ltl_median = benchmarks["lateralus_compiled"]["median_s"]
    verdict = report["verdict"]
    assert verdict["compiled_port_wins"] == (ltl_median < py_median)
    assert verdict["bounty_submission_condition_met"] == verdict["compiled_port_wins"]
    assert verdict["python_median_s"] == py_median
    assert verdict["lateralus_median_s"] == ltl_median

    saved = report["saved_outputs"]

    def resolve_saved(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else PROJECT_ROOT / path

    py_text = resolve_saved(saved["python"]).read_text(encoding="utf-8")
    ltl_text = resolve_saved(saved["lateralus_compiled"]).read_text(encoding="utf-8")
    assert py_text == ltl_text == CANONICAL_OUTPUT


def test_benchmark_refuses_post_timing_output_mismatch(tmp_path, monkeypatch):
    class FakeProc:
        def __init__(self, stdout: str):
            self.stdout = stdout
            self.stderr = ""

    out_dir = tmp_path / "results"
    fake_bin = tmp_path / "fake_bin"

    def fake_measure_pair(cmd_a, cmd_b, *, warmup, iters):
        result_a = {
            "command": cmd_a,
            "warmup_runs": warmup,
            "samples_s": [0.1],
            "median_s": 0.1,
            "min_s": 0.1,
            "max_s": 0.1,
            "mean_s": 0.1,
        }
        result_b = {
            "command": cmd_b,
            "warmup_runs": warmup,
            "samples_s": [0.01],
            "median_s": 0.01,
            "min_s": 0.01,
            "max_s": 0.01,
            "mean_s": 0.01,
        }
        return result_a, result_b, "identical-pre\n", "DIFFERENT-POST\n"

    monkeypatch.setattr(bench.shutil, "which", lambda _name: "/usr/bin/gcc")
    monkeypatch.setattr(
        bench,
        "build_compiled_port",
        lambda build_dir: (
            fake_bin,
            {
                "excluded_from_timing": True,
                "commands": [],
                "transpile_seconds": 0.0,
                "gcc_seconds": 0.0,
                "total_seconds": 0.0,
            },
        ),
    )
    monkeypatch.setattr(bench, "run_checked", lambda cmd, cwd=None: FakeProc("identical-pre\n"))
    monkeypatch.setattr(bench, "measure_pair", fake_measure_pair)

    with pytest.raises(SystemExit) as exc_info:
        bench.main(["--iters", "1", "--warmup", "0", "--output-dir", str(out_dir)])

    assert exc_info.value.code != 0
    assert "mismatch" in str(exc_info.value).lower()
    assert not (out_dir / "benchmark.json").exists()
    assert not (out_dir / "benchmark.md").exists()
    assert not (out_dir / "output_python.txt").exists()
    assert not (out_dir / "output_lateralus_c.txt").exists()
