#!/usr/bin/env python3
"""Benchmark the Python rainfall gauge reference against the compiled Lateralus port.

Compilation happens before any timing. Each implementation is warmed up, then
measured end-to-end over repeated runs; the median wall time decides the verdict.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
PY_FILE = HERE / "rainfall_gauge.py"
LTL_FILE = HERE / "rainfall_gauge.ltl"
DEFAULT_OUTPUT_DIR = HERE / "results"
ISSUE_URL = "https://github.com/bad-antics/lateralus-lang/issues/2195"
UNITS = "tenths_of_a_millimeter"
DEFAULT_READINGS = [0, 3, 5, 0, 2]


def run_checked(cmd: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run a command, raising with captured stderr if it exits non-zero."""
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"command failed rc={proc.returncode}: {cmd!r}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def build_compiled_port(build_dir: Path) -> tuple[Path, dict]:
    """Transpile the Lateralus port and compile it with gcc. Returns (binary, info).

    All timing here is recorded separately from the run measurements.
    """
    c_out = build_dir / "rainfall_gauge.c"
    bin_out = build_dir / "rainfall_gauge_c"
    transpile_cmd = [sys.executable, "-m", "lateralus_lang", "c", str(LTL_FILE), "-o", str(c_out)]
    gcc_cmd = ["gcc", "-O2", "-std=c99", "-o", str(bin_out), str(c_out), "-lm"]

    t0 = time.perf_counter()
    run_checked(transpile_cmd, cwd=REPO)
    transpile_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    run_checked(gcc_cmd)
    gcc_s = time.perf_counter() - t0

    info = {
        "excluded_from_timing": True,
        "commands": [transpile_cmd, gcc_cmd],
        "transpile_seconds": transpile_s,
        "gcc_seconds": gcc_s,
        "total_seconds": transpile_s + gcc_s,
    }
    return bin_out, info


def time_command(cmd: list[str]) -> tuple[float, str]:
    """Measure one end-to-end subprocess run with perf_counter (includes startup)."""
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"run failed rc={proc.returncode}: {cmd!r}\nSTDERR:\n{proc.stderr}")
    return elapsed, proc.stdout


def summarize_samples(samples: list[float]) -> dict:
    """Return raw samples plus median/min/max/mean summary."""
    return {
        "samples_s": samples,
        "median_s": statistics.median(samples),
        "min_s": min(samples),
        "max_s": max(samples),
        "mean_s": statistics.mean(samples),
    }


def measure_pair(
    cmd_a: list[str], cmd_b: list[str], *, warmup: int, iters: int
) -> tuple[dict, dict, str, str]:
    """Warm up both commands, then alternate measured runs to reduce drift."""
    for _ in range(warmup):
        time_command(cmd_a)
        time_command(cmd_b)

    samples_a: list[float] = []
    samples_b: list[float] = []
    out_a = ""
    out_b = ""
    for idx in range(iters):
        if idx % 2 == 0:
            dt, out_a = time_command(cmd_a)
            samples_a.append(dt)
            dt, out_b = time_command(cmd_b)
            samples_b.append(dt)
        else:
            dt, out_b = time_command(cmd_b)
            samples_b.append(dt)
            dt, out_a = time_command(cmd_a)
            samples_a.append(dt)

    result_a = {"command": cmd_a, "warmup_runs": warmup, **summarize_samples(samples_a)}
    result_b = {"command": cmd_b, "warmup_runs": warmup, **summarize_samples(samples_b)}
    return result_a, result_b, out_a, out_b


def verdict_for(python_median: float, lateralus_median: float) -> dict:
    """Compare medians and produce the explicit bounty submission verdict."""
    compiled_wins = lateralus_median < python_median
    return {
        "compiled_port_wins": compiled_wins,
        "python_median_s": python_median,
        "lateralus_median_s": lateralus_median,
        "speedup_median": python_median / lateralus_median,
        "bounty_submission_condition_met": compiled_wins,
        "statement": (
            "Compiled Lateralus port beat the Python reference on median end-to-end "
            "wall time, so the issue's performance condition for submission is met."
            if compiled_wins
            else "Compiled Lateralus port did NOT beat the Python reference on median "
            "end-to-end wall time; the issue's performance condition for submission is not met."
        ),
    }


def tool_version(cmd: list[str], *, cwd: Path | None = None) -> str | None:
    """Return the first line of a tool's version output, or None if unavailable."""
    try:
        proc = run_checked(cmd, cwd=cwd)
    except (OSError, RuntimeError):
        return None
    lines = (proc.stdout or proc.stderr).strip().splitlines()
    return lines[0] if lines else None


def display_path(path: Path) -> str:
    """Prefer a repo-relative path for saved-output references when possible."""
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def collect_environment() -> dict:
    """Record runtime environment metadata for the report."""
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "cpu_count": os.cpu_count(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "gcc_version": tool_version(["gcc", "--version"]),
        "lateralus_version": tool_version(
            [sys.executable, "-m", "lateralus_lang", "--version"], cwd=REPO
        ),
    }


def write_markdown(report: dict, path: Path) -> None:
    """Write a readable benchmark summary with raw samples and verdict."""
    env = report["environment"]
    verdict = report["verdict"]
    py = report["benchmarks"]["python"]
    ltl = report["benchmarks"]["lateralus_compiled"]
    lines = [
        "# Rainfall Gauge Benchmark Results",
        "",
        f"Issue: {report['issue']}",
        f"Run (UTC): {report['timestamp_utc']}",
        "",
        "## Environment",
        "",
        f"- Platform: {env['platform']} ({env['machine']})",
        f"- CPU count: {env['cpu_count']}",
        f"- Python: {env['python_version']} ({env['python_executable']})",
        f"- gcc: {env['gcc_version']}",
        f"- Lateralus: {env['lateralus_version']}",
        "",
        "## Methodology",
        "",
        "- Input: deterministic readings "
        f"`{report['input']['readings']}` in {report['input']['units']} "
        "(embedded in both programs).",
        f"- Warmup runs per implementation: {report['methodology']['warmup_runs']}",
        f"- Measured runs per implementation: {report['methodology']['measured_runs']}",
        f"- Timing: `time.perf_counter()` around `subprocess.run` "
        f"({report['methodology']['timer']}), includes process startup; alternating order.",
        "- Compilation is outside the timer; compile durations are recorded separately.",
        "  Lateralus compile commands: "
        + "; ".join("`" + " ".join(cmd) + "`" for cmd in report["compile"]["commands"]),
        f"- Compile duration (separate, excluded): "
        f"{report['compile']['total_seconds']:.6f} s "
        f"(transpile {report['compile']['transpile_seconds']:.6f} s, "
        f"gcc {report['compile']['gcc_seconds']:.6f} s)",
        "",
        "## Results (end-to-end wall time, seconds)",
        "",
        "| Implementation | Runs | Median | Min | Max | Mean |",
        "|---|---|---|---|---|---|",
        f"| Python reference | {len(py['samples_s'])} | {py['median_s']:.6f} | "
        f"{py['min_s']:.6f} | {py['max_s']:.6f} | {py['mean_s']:.6f} |",
        f"| Compiled Lateralus | {len(ltl['samples_s'])} | {ltl['median_s']:.6f} | "
        f"{ltl['min_s']:.6f} | {ltl['max_s']:.6f} | {ltl['mean_s']:.6f} |",
        "",
        "### Raw samples (seconds)",
        "",
        "| Run | Python reference | Compiled Lateralus |",
        "|---|---|---|",
    ]
    for i, (a, b) in enumerate(zip(py["samples_s"], ltl["samples_s"])):
        lines.append(f"| {i + 1} | {a:.6f} | {b:.6f} |")
    lines += [
        "",
        "## Output equality",
        "",
        f"- Outputs match byte-for-byte: {report['outputs_match']}",
        f"- Saved outputs: `{report['saved_outputs']['python']}` and "
        f"`{report['saved_outputs']['lateralus_compiled']}`",
        "",
        "## Verdict",
        "",
        f"- Compiled port wins on median wall time: {verdict['compiled_port_wins']}",
        f"- Python median: {verdict['python_median_s']:.6f} s; "
        f"Compiled Lateralus median: {verdict['lateralus_median_s']:.6f} s; "
        f"speedup {verdict['speedup_median']:.2f}x",
        f"- Issue performance condition for submission met: "
        f"{verdict['bounty_submission_condition_met']}",
        f"- {verdict['statement']}",
        "",
        "Note: end-to-end wall time includes process startup and the workload is small "
        "(5 readings), consistent with the issue's measurement definition.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Build the port, verify outputs, measure both, write results and verdict."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iters", type=int, default=21, help="measured runs per implementation")
    parser.add_argument("--warmup", type=int, default=3, help="warmup runs per implementation")
    parser.add_argument(
        "--python-cmd",
        default=sys.executable,
        help="Python interpreter used to run the reference (default: current interpreter)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="directory for benchmark.json/markdown and saved outputs",
    )
    args = parser.parse_args(argv)
    if args.iters < 1:
        parser.error("--iters must be >= 1")

    if shutil.which("gcc") is None:
        raise SystemExit("gcc is required to build the Lateralus port")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="rainfall_gauge_build_") as tmp:
        bin_path, compile_info = build_compiled_port(Path(tmp))

        python_cmd = [args.python_cmd, str(PY_FILE)]
        lateralus_cmd = [str(bin_path)]

        py_check = run_checked(python_cmd)
        ltl_check = run_checked(lateralus_cmd)
        outputs_match = py_check.stdout == ltl_check.stdout
        if not outputs_match:
            raise SystemExit(
                "Output mismatch before timing:\n"
                f"PYTHON:\n{py_check.stdout}\nLATERALUS:\n{ltl_check.stdout}"
            )

        py_result, ltl_result, py_out, ltl_out = measure_pair(
            python_cmd, lateralus_cmd, warmup=args.warmup, iters=args.iters
        )
        outputs_match = py_out == ltl_out
        if not outputs_match:
            raise SystemExit(
                "Output mismatch after timing; refusing to write results:\n"
                f"PYTHON:\n{py_out}\nLATERALUS:\n{ltl_out}"
            )

    py_output_path = args.output_dir / "output_python.txt"
    ltl_output_path = args.output_dir / "output_lateralus_c.txt"
    py_output_path.write_text(py_out, encoding="utf-8")
    ltl_output_path.write_text(ltl_out, encoding="utf-8")

    report = {
        "issue": ISSUE_URL,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": collect_environment(),
        "input": {
            "readings": DEFAULT_READINGS,
            "units": UNITS,
            "deterministic": True,
        },
        "methodology": {
            "warmup_runs": args.warmup,
            "measured_runs": args.iters,
            "order": "alternating python/lateralus per run",
            "timer": "time.perf_counter wrapping subprocess.run(capture_output=True)",
            "includes_process_startup": True,
            "compile_in_timer": False,
        },
        "compile": compile_info,
        "benchmarks": {
            "python": py_result,
            "lateralus_compiled": ltl_result,
        },
        "outputs_match": outputs_match,
        "saved_outputs": {
            "python": display_path(py_output_path),
            "lateralus_compiled": display_path(ltl_output_path),
        },
        "verdict": verdict_for(py_result["median_s"], ltl_result["median_s"]),
    }

    json_path = args.output_dir / "benchmark.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path = args.output_dir / "benchmark.md"
    write_markdown(report, md_path)

    verdict = report["verdict"]
    print(f"Python median:         {verdict['python_median_s']:.6f} s")
    print(f"Compiled Lateralus:    {verdict['lateralus_median_s']:.6f} s")
    print(f"Compiled port wins:    {verdict['compiled_port_wins']}")
    print(f"Submission condition:  {verdict['bounty_submission_condition_met']}")
    print(f"Wrote {json_path}, {md_path}, {py_output_path}, {ltl_output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
