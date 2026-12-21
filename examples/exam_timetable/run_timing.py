#!/usr/bin/env python3
"""Build and time the exam timetable port against the Python reference.

Compilation/transpilation happens once in a temporary directory and is
recorded separately as excluded from all timing samples. Every timed sample
runs a fresh subprocess around the full benchmark; outputs are checked
against the reference on every run.
"""

from __future__ import annotations

import argparse
import datetime
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
LTL_SOURCE = HERE / "exam_timetable.ltl"
REFERENCE = HERE / "reference.py"
DEFAULT_OUT = HERE / "TIMING.md"

EXPECTED_LINES = 7
SELF_CHECK_INDEX = 5


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def _tool_version(cmd: list[str], env: dict[str, str] | None = None) -> str:
    try:
        proc = _run(cmd, env=env)
    except OSError as exc:
        return f"unavailable ({exc})"
    if proc.returncode != 0:
        return f"unavailable (exit {proc.returncode})"
    return _first_line(proc.stdout) or "unknown"


def _lateralus_command() -> tuple[list[str], dict[str, str]]:
    env = dict(os.environ)
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPO_ROOT) if not existing else f"{REPO_ROOT}{os.pathsep}{existing}"
    exe = shutil.which("lateralus")
    if exe:
        return [exe], env
    return [sys.executable, "-m", "lateralus_lang"], env


def _validate_output(stdout: str) -> list[int]:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if len(lines) != EXPECTED_LINES:
        raise SystemExit(f"expected {EXPECTED_LINES} output lines, got {len(lines)}: {lines!r}")
    try:
        values = [int(line) for line in lines]
    except ValueError as exc:
        raise SystemExit(f"non-integer output line: {lines!r}") from exc
    if values[SELF_CHECK_INDEX] != 0:
        raise SystemExit(f"self_check_failures is {values[SELF_CHECK_INDEX]}, expected 0")
    return values


def _time_backends(
    backends: dict[str, list[str]], warmup: int, runs: int, expected: str
) -> tuple[dict[str, list[float]], list[list[str]], list[list[str]]]:
    names = list(backends)
    samples: dict[str, list[float]] = {name: [] for name in names}
    warmup_orders: list[list[str]] = []
    for round_index in range(warmup):
        ordered = names if round_index % 2 == 0 else list(reversed(names))
        warmup_orders.append(ordered)
        for name in ordered:
            proc = _run(backends[name])
            if proc.returncode != 0:
                raise SystemExit(f"{name} warmup {round_index + 1} failed (exit {proc.returncode})")
            if proc.stdout != expected:
                raise SystemExit(f"{name} warmup {round_index + 1} output differs from reference")
    run_orders: list[list[str]] = []
    for round_index in range(runs):
        ordered = names if round_index % 2 == 0 else list(reversed(names))
        run_orders.append(ordered)
        for name in ordered:
            start = time.perf_counter()
            proc = subprocess.run(
                backends[name],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            elapsed = time.perf_counter() - start
            if proc.returncode != 0:
                raise SystemExit(f"{name} run {round_index + 1} failed (exit {proc.returncode})")
            if proc.stdout != expected:
                raise SystemExit(f"{name} run {round_index + 1} output differs from reference")
            samples[name].append(elapsed)
    return samples, warmup_orders, run_orders


def _summary(samples: list[float]) -> dict[str, float]:
    return {
        "min": min(samples),
        "median": statistics.median(samples),
        "mean": statistics.fmean(samples),
        "stdev": statistics.stdev(samples) if len(samples) > 1 else 0.0,
    }


def _order_line(label: str, ordered: list[str]) -> str:
    return f"- {label}: " + " then ".join(f"`{name}`" for name in ordered)


def _display(cmd: list[str]) -> str:
    return " ".join(cmd)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=9)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--gcc", default="gcc")
    parser.add_argument("--gcc-flags", default="-O2 -std=c99")
    args = parser.parse_args()

    if args.runs < 1 or args.warmup < 0:
        parser.error("--runs must be >= 1 and --warmup must be >= 0")

    generated_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lat_cmd, lat_env = _lateralus_command()
    gcc_flags = args.gcc_flags.split()

    # --- Build phase: entirely outside the timed region ---------------------
    with tempfile.TemporaryDirectory(prefix="exam_timetable_build_") as tmp:
        tmp_dir = Path(tmp)
        c_file = tmp_dir / "exam_timetable.c"
        binary = tmp_dir / "exam_timetable"

        transpile_cmd = [*lat_cmd, "c", str(LTL_SOURCE), "-o", str(c_file)]
        t0 = time.perf_counter()
        transpile = _run(transpile_cmd, env=lat_env)
        transpile_seconds = time.perf_counter() - t0
        if transpile.returncode != 0 or not c_file.is_file():
            sys.stderr.write(transpile.stdout)
            sys.stderr.write(transpile.stderr)
            raise SystemExit(f"transpile failed (exit {transpile.returncode})")

        gcc_cmd = [args.gcc, *gcc_flags, "-o", str(binary), str(c_file), "-lm"]
        t0 = time.perf_counter()
        build = _run(gcc_cmd)
        build_seconds = time.perf_counter() - t0
        if build.returncode != 0 or not binary.is_file():
            sys.stderr.write(build.stdout)
            sys.stderr.write(build.stderr)
            raise SystemExit(f"gcc failed (exit {build.returncode})")

        # --- Parity precheck (also untimed) ---------------------------------
        py_cmd = [sys.executable, str(REFERENCE)]
        ref_proc = _run(py_cmd)
        if ref_proc.returncode != 0:
            raise SystemExit(f"reference failed (exit {ref_proc.returncode})")
        reference_values = _validate_output(ref_proc.stdout)

        bin_cmd = [str(binary)]
        bin_proc = _run(bin_cmd)
        if bin_proc.returncode != 0:
            raise SystemExit(f"compiled binary failed (exit {bin_proc.returncode})")
        bin_values = _validate_output(bin_proc.stdout)
        if ref_proc.stdout != bin_proc.stdout:
            raise SystemExit("compiled binary output is not byte-identical to reference")

        # --- Timed region: fresh process per sample -------------------------
        backends = {"python": py_cmd, "lateralus-c": bin_cmd}
        samples, warmup_orders, run_orders = _time_backends(
            backends, args.warmup, args.runs, ref_proc.stdout
        )
        py_samples = samples["python"]
        bin_samples = samples["lateralus-c"]
        py_summary = _summary(py_samples)
        bin_summary = _summary(bin_samples)
        speedup = py_summary["median"] / bin_summary["median"]

        env_rows = [
            ("Generated at", generated_at),
            ("Platform", platform.platform()),
            ("Processor", platform.processor() or "unknown"),
            ("CPU count", str(os.cpu_count())),
            ("Python", platform.python_version()),
            ("gcc", _tool_version([args.gcc, "--version"])),
            ("lateralus", _tool_version([*lat_cmd, "--version"], env=lat_env)),
            ("Repository root", str(REPO_ROOT)),
            ("Working directory", str(REPO_ROOT)),
        ]
        order_lines = [
            "Backends are interleaved within every warmup round and timed run.",
            "The order alternates each round: odd rounds run `python` first,",
            "even rounds run `lateralus-c` first.",
            "",
            "Warmup rounds:",
            "",
        ]
        if warmup_orders:
            order_lines.extend(
                _order_line(f"Warmup {index}", order)
                for index, order in enumerate(warmup_orders, start=1)
            )
        else:
            order_lines.append("- none")
        order_lines += ["", "Timed runs:", ""]
        order_lines.extend(
            _order_line(f"Timed run {index}", order)
            for index, order in enumerate(run_orders, start=1)
        )

        report = [
            "# Exam timetable scoring: timing report",
            "",
            "This report is generated by `examples/exam_timetable/run_timing.py`.",
            "All numbers below come from actual runs in this environment; every",
            "sample is listed, not just the best one.",
            "",
            "## Input and deterministic move sequence (synthetic data only)",
            "",
            "- Synthetic benchmark case: `n_exams = 30`, `n_periods = 8`,",
            "  `n_pairs = 180`, `n_moves = 50000`.",
            "- LCG constants shared by `reference.py` and `exam_timetable.ltl`:",
            "  `mod = 2147483648`, `mul = 1103515245`, `inc = 12345`, `seed = 20261220`.",
            "- Each move draws twice: `exam = state % (n_exams + 2) - 1`,",
            "  `new_period = state % (n_periods + 1)`; illegal moves and same-period",
            "  no-ops are included.",
            "- Move-stream checksum constants: `mul = 131`, `mod = 1000000007`.",
            f"- Move-stream checksum: `{reference_values[6]}` (identical in both ports).",
            "- No real pupil or candidate data is used; case data is fixed-seed synthetic.",
            "",
            "Output contract (7 integers, one per line) produced identically by both ports:",
            "",
            "```text",
            *[str(value) for value in reference_values],
            "```",
            "",
            "Parity precheck: Python reference stdout and compiled Lateralus stdout are",
            "byte-identical, and every timed run re-checked stdout against the reference.",
            "",
            "## Build (excluded from timing)",
            "",
            "Transpilation and C compilation happen once in a temporary directory before",
            "any measurement. Their durations are recorded here for completeness and are",
            "**excluded from all timing samples**.",
            "",
            "| Step | Command | Exit code | Duration (s, excluded) |",
            "|---|---|---|---|",
            f"| Transpile (Lateralus -> C) | `{_display(transpile_cmd)}` | {transpile.returncode} | {transpile_seconds:.4f} |",
            f"| Compile C | `{_display(gcc_cmd)}` | {build.returncode} | {build_seconds:.4f} |",
            "",
            "The `lateralus c` step ran with the repository root prepended to `PYTHONPATH`",
            "so the local `lateralus_lang` package was used.",
            "",
            "## Measurement method",
            "",
            "- Timer: `time.perf_counter()` around each `subprocess.run` call.",
            "- Unit: seconds (wall-clock), including process startup for each run.",
            "- Each sample launches a fresh process; output is captured and compared",
            "  against the reference stdout.",
            "- Backends are interleaved within every warmup round and timed run; the",
            "  per-round order alternates and is recorded under Measurement order.",
            f"- Warmup runs per backend (discarded): {args.warmup}.",
            f"- Timed runs per backend: {args.runs}.",
            "",
            "| Backend | Command |",
            "|---|---|",
            f"| `python` | `{_display(py_cmd)}` |",
            f"| `lateralus-c` | `{_display(bin_cmd)}` (compiled from `{LTL_SOURCE.relative_to(REPO_ROOT)}`) |",
            "",
            "## Measurement order",
            "",
            *order_lines,
            "",
            "## Per-run samples (seconds)",
            "",
            "| Run | python (s) | lateralus-c (s) |",
            "|---:|---:|---:|",
        ]
        for index, (py_s, bin_s) in enumerate(zip(py_samples, bin_samples), start=1):
            report.append(f"| {index} | {py_s:.6f} | {bin_s:.6f} |")
        report += [
            "",
            "## Summary (seconds)",
            "",
            "| Backend | min | median | mean | stdev |",
            "|---|---:|---:|---:|---:|",
            f"| `python` | {py_summary['min']:.6f} | {py_summary['median']:.6f} | {py_summary['mean']:.6f} | {py_summary['stdev']:.6f} |",
            f"| `lateralus-c` | {bin_summary['min']:.6f} | {bin_summary['median']:.6f} | {bin_summary['mean']:.6f} | {bin_summary['stdev']:.6f} |",
            "",
            f"Median speed-up (`python` / `lateralus-c`): {speedup:.2f}x.",
            "",
            "## Environment",
            "",
            "| Item | Value |",
            "|---|---|",
        ]
        for key, value in env_rows:
            report.append(f"| {key} | {value.replace('|', '/')} |")
        report += [
            "",
            "## Notes",
            "",
            "- Benchmark inputs are synthetic; no real pupil or candidate data is involved.",
            "- Measurements were taken in the task sandbox environment; absolute numbers",
            "  vary with hardware and load, which is why all repeated samples are listed.",
            "- Compilation time is excluded from every sample above; each sample measures",
            "  only one fresh-process execution of the full 50,000-move benchmark.",
            "",
        ]

        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = REPO_ROOT / out_path
        out_path.write_text("\n".join(report), encoding="utf-8")

    print(f"Wrote {out_path}")
    print(f"python median:       {py_summary['median']:.6f} s")
    print(f"lateralus-c median:  {bin_summary['median']:.6f} s")
    print(f"speed-up (median):   {speedup:.2f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
