#!/usr/bin/env python3
"""Build, cross-check, and benchmark the queue replay implementations.

Correctness gate:
  * Python and native Lateralus outputs must be byte-identical on the pinned trace.
  * Sample must be 8 served / 2 dropped / 6 waiting; all 36 cases must match the
    independent timestamped FIFO.
  * Empty stdin and an invalid-size input must behave identically in both.

Performance gate (only after correctness passes):
  * Same trace file, same full workload (sample + 36 cases + 1,000,000 ticks).
  * Warmups followed by alternating-order measured subprocess runs.
  * Median wall time from every raw sample; no sample is dropped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
PY_SCRIPT = HERE / "python" / "queue_replay.py"
LTL_SCRIPT = HERE / "lateralus" / "queue_replay.ltl"
TRACE = HERE / "trace" / "trace_1m.bin"
TRACE_SHA = HERE / "trace" / "trace_1m.sha256"
BUILD_DIR = HERE / "build"
TRACE_TICKS = 1_000_000
HASH_MOD = 2_147_483_647
CLAIM_STATUS = "unconfirmed"
MAX_BATCH = 55

sys.path.insert(0, str(HERE / "trace"))
import generate_trace  # noqa: E402


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def command_env() -> dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + existing if existing else "")
    return env


def first_line(cmd: list[str]) -> str | None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = (proc.stdout or proc.stderr).strip()
    return text.splitlines()[0] if text else None


def environment_info() -> dict[str, Any]:
    cpu_model = None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    git_rev = first_line(["git", "rev-parse", "HEAD"])
    git_dirty = None
    try:
        status = subprocess.run(
            ["git", "status", "--short"], cwd=REPO_ROOT, capture_output=True, text=True
        )
        if status.returncode == 0:
            git_dirty = bool(status.stdout.strip())
    except OSError:
        pass
    return {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "cpu_model": cpu_model,
        "cpu_count": os.cpu_count(),
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "gcc_version": first_line(["gcc", "--version"]),
        "lateralus_version": first_line([sys.executable, "-m", "lateralus_lang", "--version"]),
        "git_revision": git_rev,
        "git_worktree_dirty": git_dirty,
    }


def run_checked(cmd: list[str], *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"command failed rc={proc.returncode}: {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def build_native(env: dict[str, str]) -> dict[str, Any]:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    c_out = BUILD_DIR / "queue_replay.c"
    bin_out = BUILD_DIR / "queue_replay_c"
    transpile_cmd = [
        sys.executable,
        "-m",
        "lateralus_lang",
        "c",
        rel(LTL_SCRIPT),
        "-o",
        rel(c_out),
    ]
    t0 = time.perf_counter()
    run_checked(transpile_cmd, cwd=REPO_ROOT, env=env)
    transpile_s = time.perf_counter() - t0

    gcc_cmd = ["gcc", "-O2", "-std=c99", "-o", rel(bin_out), rel(c_out), "-lm"]
    t1 = time.perf_counter()
    run_checked(gcc_cmd, cwd=REPO_ROOT, env=env)
    gcc_s = time.perf_counter() - t1

    if not bin_out.is_file():
        raise RuntimeError(f"native binary missing after build: {bin_out}")
    return {
        "binary": bin_out,
        "c_source": c_out,
        "transpile_command": transpile_cmd,
        "gcc_command": gcc_cmd,
        "transpile_seconds": round(transpile_s, 6),
        "gcc_seconds": round(gcc_s, 6),
        "build_seconds_total": round(transpile_s + gcc_s, 6),
        "c_source_bytes": c_out.stat().st_size,
        "binary_bytes": bin_out.stat().st_size,
    }


def rolling_hash(data: bytes) -> int:
    h = 0
    for b in data:
        h = (h * 131 + b) % HASH_MOD
    return h


def parse_kv(line: str) -> tuple[str, dict[str, str]]:
    parts = line.split()
    if not parts:
        raise ValueError("empty output line")
    values: dict[str, str] = {}
    for token in parts[1:]:
        if "=" not in token:
            raise ValueError(f"malformed token {token!r} in {line!r}")
        key, value = token.split("=", 1)
        values[key] = value
    return parts[0], values


def as_int(values: dict[str, str], key: str) -> int:
    return int(values[key])


def run_python_via_file(trace_path: Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, str(PY_SCRIPT), "--trace", str(trace_path)],
        cwd=REPO_ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )


def run_python_no_trace() -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, str(PY_SCRIPT)],
        cwd=REPO_ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )


def run_native_with_stdin(binary: Path, stdin_data: bytes | None, path: Path | None = None) -> subprocess.CompletedProcess[bytes]:
    if path is not None:
        with path.open("rb") as fh:
            return subprocess.run(
                [str(binary)], cwd=REPO_ROOT, stdin=fh, capture_output=True
            )
    return subprocess.run(
        [str(binary)], cwd=REPO_ROOT, input=stdin_data if stdin_data is not None else b"",
        capture_output=True,
    )


def parse_suite_output(text: str, expected_sha: str) -> dict[str, Any]:
    lines = text.splitlines()
    sample: dict[str, Any] | None = None
    cases: list[dict[str, Any]] = []
    summary: dict[str, Any] | None = None
    trace_line: dict[str, Any] | None = None

    for line in lines:
        kind, values = parse_kv(line)
        if kind == "sample":
            sample = {
                "cap": as_int(values, "cap"),
                "service": as_int(values, "service"),
                "served": as_int(values, "served"),
                "dropped": as_int(values, "dropped"),
                "waiting": as_int(values, "waiting"),
                "fifo_served": as_int(values, "fifo_served"),
                "fifo_dropped": as_int(values, "fifo_dropped"),
                "fifo_waiting": as_int(values, "fifo_waiting"),
                "parity": values["parity"],
            }
        elif kind == "case":
            cases.append(
                {
                    "index": as_int(values, "index"),
                    "cap": as_int(values, "cap"),
                    "service": as_int(values, "service"),
                    "served": as_int(values, "served"),
                    "dropped": as_int(values, "dropped"),
                    "waiting": as_int(values, "waiting"),
                    "fifo_served": as_int(values, "fifo_served"),
                    "fifo_dropped": as_int(values, "fifo_dropped"),
                    "fifo_waiting": as_int(values, "fifo_waiting"),
                    "parity": values["parity"],
                }
            )
        elif kind == "summary":
            summary = {"cases": as_int(values, "cases"), "matched": as_int(values, "matched")}
        elif kind == "trace":
            if "skipped" in values:
                trace_line = {"bytes": as_int(values, "bytes"), "skipped": as_int(values, "skipped")}
            elif "error" in values:
                trace_line = {"bytes": as_int(values, "bytes"), "error": values["error"]}
            else:
                trace_line = {
                    "bytes": as_int(values, "bytes"),
                    "input_hash": as_int(values, "input_hash"),
                    "served": as_int(values, "served"),
                    "dropped": as_int(values, "dropped"),
                    "waiting": as_int(values, "waiting"),
                    "residual": as_int(values, "residual"),
                }
        else:
            raise ValueError(f"unknown output record {kind!r}")

    if sample is None or summary is None or trace_line is None:
        raise ValueError("missing sample, summary, or trace record")
    if len(cases) != 36:
        raise ValueError(f"expected 36 cases, got {len(cases)}")
    if sample["served"] != 8 or sample["dropped"] != 2 or sample["waiting"] != 6 or sample["parity"] != "ok":
        raise ValueError(f"sample mismatch: {sample}")
    if [c["index"] for c in cases] != list(range(1, 37)):
        raise ValueError("case indices are not 1..36 in order")
    if any(c["parity"] != "ok" for c in cases):
        raise ValueError("at least one case failed parity")
    if summary != {"cases": 36, "matched": 36}:
        raise ValueError(f"summary mismatch: {summary}")
    if not (0 in {c["cap"] for c in cases} and 0 in {c["service"] for c in cases}):
        raise ValueError("case matrix does not cover zero capacity and zero service")
    if trace_line.get("bytes") != TRACE_TICKS:
        raise ValueError(f"trace record has wrong size: {trace_line}")
    if trace_line.get("residual") is None or trace_line.get("input_hash") is None:
        raise ValueError(f"trace record incomplete: {trace_line}")

    return {
        "sample": sample,
        "cases": cases,
        "summary": summary,
        "trace": trace_line,
        "trace_sha256": expected_sha,
        "output_lines": len(lines),
    }


def correctness_gate(binary: Path, trace_path: Path, trace_data: bytes, trace_sha: str) -> tuple[dict[str, Any], bytes]:
    py_proc = run_python_via_file(trace_path)
    nat_proc = run_native_with_stdin(binary, None, trace_path)
    if py_proc.returncode != 0:
        raise RuntimeError(f"Python suite failed rc={py_proc.returncode}: {py_proc.stderr.decode(errors='replace')}")
    if nat_proc.returncode != 0:
        raise RuntimeError(f"native suite failed rc={nat_proc.returncode}: {nat_proc.stderr.decode(errors='replace')}")
    if py_proc.stdout != nat_proc.stdout:
        raise RuntimeError("byte-for-byte mismatch between Python and native output on full trace")

    text = py_proc.stdout.decode("utf-8")
    parsed = parse_suite_output(text, trace_sha)
    if parsed["trace"]["bytes"] != len(trace_data):
        raise RuntimeError("trace byte count mismatch")
    if parsed["trace"]["input_hash"] != rolling_hash(trace_data):
        raise RuntimeError("trace input_hash mismatch against independently computed hash")

    py_empty = run_python_no_trace()
    nat_empty = run_native_with_stdin(binary, b"")
    empty_match = (
        py_empty.returncode == nat_empty.returncode == 0
        and py_empty.stdout == nat_empty.stdout
        and py_empty.stdout.decode("utf-8").splitlines()[-1] == "trace bytes=0 skipped=1"
    )
    if not empty_match:
        raise RuntimeError("empty-input behavior differs between Python and native")

    bad_data = b"\x01\x02\x03"
    import tempfile

    with tempfile.NamedTemporaryFile(prefix="queue_bad_", suffix=".bin", delete=False) as tf:
        tf.write(bad_data)
        bad_path = Path(tf.name)
    try:
        py_bad = run_python_via_file(bad_path)
        nat_bad = run_native_with_stdin(binary, bad_data)
    finally:
        bad_path.unlink(missing_ok=True)
    bad_match = (
        py_bad.returncode == nat_bad.returncode != 0
        and py_bad.stdout == nat_bad.stdout
        and py_bad.stdout.decode("utf-8").splitlines()[-1]
        == f"trace bytes={len(bad_data)} error=input_size"
    )
    if not bad_match:
        raise RuntimeError("invalid-size input behavior differs between Python and native")

    parsed.update(
        {
            "outputs_identical": True,
            "empty_input_match": empty_match,
            "invalid_size_input_match": bad_match,
            "invalid_size_exit_codes": [py_bad.returncode, nat_bad.returncode],
        }
    )
    return parsed, py_proc.stdout


def timed_python(trace_path: Path) -> float:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(PY_SCRIPT), "--trace", str(trace_path)],
        cwd=REPO_ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"timed Python run failed rc={proc.returncode}")
    return elapsed


def timed_native(binary: Path, trace_path: Path) -> float:
    t0 = time.perf_counter()
    with trace_path.open("rb") as fh:
        proc = subprocess.run(
            [str(binary)],
            cwd=REPO_ROOT,
            stdin=fh,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"timed native run failed rc={proc.returncode}")
    return elapsed


def summarize(samples: list[float]) -> dict[str, Any]:
    med = statistics.median(samples)
    return {
        "samples_seconds": [round(x, 9) for x in samples],
        "median_seconds": round(med, 9),
        "min_seconds": round(min(samples), 9),
        "max_seconds": round(max(samples), 9),
        "mean_seconds": round(statistics.mean(samples), 9),
        "mad_seconds": round(statistics.median(abs(x - med) for x in samples), 9),
    }


def benchmark(binary: Path, trace_path: Path, *, warmup: int, runs: int) -> dict[str, Any]:
    for _ in range(warmup):
        timed_python(trace_path)
        timed_native(binary, trace_path)

    py_samples: list[float] = []
    nat_samples: list[float] = []
    orders: list[str] = []
    for i in range(runs):
        if i % 2 == 0:
            py_samples.append(timed_python(trace_path))
            nat_samples.append(timed_native(binary, trace_path))
            orders.append("python,native")
        else:
            nat_samples.append(timed_native(binary, trace_path))
            py_samples.append(timed_python(trace_path))
            orders.append("native,python")

    py = summarize(py_samples)
    nat = summarize(nat_samples)
    speedup = py["median_seconds"] / nat["median_seconds"]
    native_faster = speedup > 1.0
    if native_faster:
        conclusion = (
            f"Measured median wall time: Python {py['median_seconds']:.6f} s, "
            f"native {nat['median_seconds']:.6f} s; Python/native median ratio "
            f"{speedup:.2f}x (native faster than the reconstructed Python reference on this measurement)."
        )
    else:
        conclusion = (
            f"Measured median wall time: Python {py['median_seconds']:.6f} s, "
            f"native {nat['median_seconds']:.6f} s; Python/native median ratio "
            f"{speedup:.2f}x (native was not faster than the reconstructed Python reference on this measurement; no speedup is claimed)."
        )
    return {
        "warmup_runs_each": warmup,
        "measured_runs_each": runs,
        "run_order": orders,
        "python": py,
        "native": nat,
        "speedup_python_over_native": round(speedup, 6),
        "native_faster_than_python": native_faster,
        "conclusion": conclusion,
    }


def write_markdown(result: dict[str, Any], path: Path) -> None:
    py = result["python"]
    nat = result["native"]
    env = result["environment"]
    trace = result["trace"]
    lines = [
        "# Queue Replay Performance Results",
        "",
        f"Generated (UTC): `{result['generated_at_utc']}`",
        "",
        f"Claim / funding status: **{result['claim_status']}** — see README; no funding or slot confirmation is claimed.",
        "",
        "## Measured result",
        "",
        result["conclusion"],
        "",
        f"- Speedup ratio vs reconstructed Python reference (median Python / median native): **{result['speedup_python_over_native']:.3f}x**",
        f"- Native faster than the reconstructed Python reference in this run: **{str(result['native_faster_than_python']).lower()}**",
        "- Baseline scope: the Python reference is reconstructed from the issue text because the original snippet was unavailable; this is not a claim about the original baseline or bounty eligibility.",
        "",
        "| Backend | Runs | Median (s) | Min (s) | Max (s) | Mean (s) | MAD (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Python {env['python_version']} | {result['measured_runs_each']} | {py['median_seconds']:.9f} | {py['min_seconds']:.9f} | {py['max_seconds']:.9f} | {py['mean_seconds']:.9f} | {py['mad_seconds']:.9f} |",
        f"| Native (`lateralus c` + gcc -O2) | {result['measured_runs_each']} | {nat['median_seconds']:.9f} | {nat['min_seconds']:.9f} | {nat['max_seconds']:.9f} | {nat['mean_seconds']:.9f} | {nat['mad_seconds']:.9f} |",
        "",
        "## Method",
        "",
        f"- Warmup runs per backend: {result['warmup_runs_each']}; measured runs per backend: {result['measured_runs_each']}; Python/native order alternates each measured round.",
        "- Each sample is whole-process wall time via `time.perf_counter()` around `subprocess.run`; process startup, trace I/O, 38 fixed records, and the 1,000,000-tick loop are included.",
        "- stdout/stderr are redirected to `/dev/null` during timing; byte-identical full output was verified beforehand.",
        "- No sample is discarded. Median, min, max, mean and MAD are computed from all measured samples.",
        f"- Transpilation and gcc build time are excluded from runtime samples and recorded separately ({result['build']['build_seconds_total']:.6f} s total for this run).",
        "- Same workload for both backends: fixed sample + 36 checker cases + the exact same pinned trace file (Python reads by path, native reads the file as stdin).",
        "",
        "## Workload and trace",
        "",
        f"- Trace: `{trace['path']}`",
        f"- Bytes: {trace['bytes']} (one raw byte per tick; values 0..{MAX_BATCH})",
        f"- SHA-256: `{trace['sha256']}`",
        f"- Rolling input hash (`h = (h*131 + byte) mod 2147483647`): {trace['input_hash']}",
        "- Trace parameters: capacity 5, service 2",
        f"- Trace totals: served={trace['served']}, dropped={trace['dropped']}, waiting={trace['waiting']}, residual={trace['residual']}",
        "",
        "## Commands",
        "",
        "```bash",
        "python3 benchmarks/queue_replay/run_compare.py --runs 15 --warmup 3",
        " ".join(result["commands"]["python_measured"]),
        "# native (stdin redirected to the pinned trace):",
        " ".join(result["commands"]["native_measured"]) + " < " + result["commands"]["native_stdin"],
        "```",
        "",
        "Build commands:",
        "",
        "```bash",
        " ".join(result["commands"]["transpile"]),
        " ".join(result["commands"]["gcc"]),
        "```",
        "",
        "## Environment",
        "",
        f"- Platform: `{env['platform']}`",
        f"- CPU: `{env['cpu_model']}` ({env['cpu_count']} logical CPUs)",
        f"- Python: `{env['python_implementation']} {env['python_version']}` (`{env['python_executable']}`)",
        f"- gcc: `{env['gcc_version']}`",
        f"- Lateralus: `{env['lateralus_version']}`",
        f"- Git revision: `{env['git_revision']}` (worktree dirty/uncommitted at measurement: `{env['git_worktree_dirty']}`)",
        "",
        "## Raw samples",
        "",
        "| Round | Order | Python (s) | Native (s) |",
        "|---:|---|---:|---:|",
    ]
    for i, (py_s, nat_s, order) in enumerate(
        zip(py["samples_seconds"], nat["samples_seconds"], result["run_order"]), start=1
    ):
        lines.append(f"| {i} | {order} | {py_s:.9f} | {nat_s:.9f} |")
    lines.extend(
        [
            "",
            "## Interpretation limits",
            "",
            "- These numbers describe only this machine, snapshot and run; they are not a claim about other hardware, other Python versions, or the repository's unrelated benchmarks.",
            "- The conclusion and speedup are computed from the raw samples in `performance.json`; if the ratio were <= 1 the report would state that native was not faster.",
            "- This compares native against the reconstructed Python reference, not the unavailable original snippet; slot availability, funding, review and payment remain unconfirmed.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="run correctness checks, skip benchmarking")
    parser.add_argument("--runs", type=int, default=15, help="measured runs per backend (default: 15)")
    parser.add_argument("--warmup", type=int, default=3, help="warmup runs per backend (default: 3)")
    parser.add_argument("--trace", type=Path, default=TRACE, help="pinned trace path")
    parser.add_argument("--results-dir", type=Path, default=HERE / "results", help="output directory")
    args = parser.parse_args(argv)

    if args.runs < 1:
        parser.error("--runs must be >= 1")
    if args.warmup < 0:
        parser.error("--warmup must be >= 0")

    trace_path = args.trace.resolve()
    sha_path: Path | None = None
    if trace_path == TRACE.resolve():
        sha_path = TRACE_SHA
    else:
        candidate = trace_path.with_suffix(trace_path.suffix + ".sha256")
        if candidate.is_file():
            sha_path = candidate
    ok, trace_message = generate_trace.check_trace(trace_path, sha_path)
    if not ok:
        raise RuntimeError(f"trace verification failed: {trace_message}")
    trace_data = trace_path.read_bytes()
    trace_sha = hashlib.sha256(trace_data).hexdigest()
    if max(trace_data, default=0) > MAX_BATCH:
        raise RuntimeError("trace contains batch above documented maximum")

    if shutil.which("gcc") is None:
        raise RuntimeError("gcc not found; cannot build native Lateralus binary")

    env = command_env()
    env_info = environment_info()
    if env_info["gcc_version"] is None:
        raise RuntimeError("unable to query gcc version")

    results_dir = args.results_dir.resolve()
    results_dir.mkdir(parents=True, exist_ok=True)

    build_info = build_native(env)
    binary = build_info["binary"]

    parsed, canonical_output = correctness_gate(binary, trace_path, trace_data, trace_sha)
    (results_dir / "cases.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "claim_status": CLAIM_STATUS,
                "python": rel(PY_SCRIPT),
                "lateralus": rel(LTL_SCRIPT),
                "trace": {
                    "path": rel(trace_path),
                    "bytes": len(trace_data),
                    "sha256": trace_sha,
                    "sha256_sidecar": rel(sha_path) if sha_path else None,
                    "ticks": TRACE_TICKS,
                    "max_batch": max(trace_data),
                    "values": "raw unsigned bytes, one per tick",
                },
                "workload": {
                    "sample_capacity": 5,
                    "sample_service": 2,
                    "sample_batches": [4, 5, 0, 1],
                    "case_capacities": [0, 1, 2, 3, 5, 8],
                    "case_services": [0, 1, 2, 3, 5, 8],
                    "case_batches": [4, 5, 0, 1, 0, 3, 7, 2],
                    "trace_capacity": 5,
                    "trace_service": 2,
                },
                "correctness": parsed,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (results_dir / "output.txt").write_bytes(canonical_output)
    print(f"correctness ok: 36/36 cases, sample 8/2/6, trace bytes={len(trace_data)}, output identical ({len(canonical_output)} bytes)")

    if args.check_only:
        return 0

    perf = benchmark(binary, trace_path, warmup=args.warmup, runs=args.runs)

    py_cmd = [sys.executable, rel(PY_SCRIPT), "--trace", rel(trace_path)]
    native_cmd = [rel(binary)]
    result: dict[str, Any] = {
        "schema": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "claim_status": CLAIM_STATUS,
        "source_note": (
            "Issue text was the only source for semantics; the original Python snippet and "
            "its 36 cases were not present in the snapshot. The Python reference and the "
            "6x6 case matrix are reconstructed and disclosed as such."
        ),
        "environment": env_info,
        "commands": {
            "transpile": build_info["transpile_command"],
            "gcc": build_info["gcc_command"],
            "python_measured": py_cmd,
            "native_measured": native_cmd,
            "native_stdin": rel(trace_path),
        },
        "build": {
            "transpile_seconds": build_info["transpile_seconds"],
            "gcc_seconds": build_info["gcc_seconds"],
            "build_seconds_total": build_info["build_seconds_total"],
            "c_source_bytes": build_info["c_source_bytes"],
            "binary_bytes": build_info["binary_bytes"],
            "excluded_from_runtime_samples": True,
        },
        "trace": {
            "path": rel(trace_path),
            "bytes": len(trace_data),
            "sha256": trace_sha,
            "input_hash": parsed["trace"]["input_hash"],
            "served": parsed["trace"]["served"],
            "dropped": parsed["trace"]["dropped"],
            "waiting": parsed["trace"]["waiting"],
            "residual": parsed["trace"]["residual"],
        },
        "correctness": {
            "outputs_identical": parsed["outputs_identical"],
            "cases_matched": parsed["summary"]["matched"],
            "output_sha256": hashlib.sha256(canonical_output).hexdigest(),
            "cases_file": "cases.json",
            "output_file": "output.txt",
        },
        **perf,
    }

    (results_dir / "performance.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    write_markdown(result, results_dir / "performance.md")
    print(f"python median={perf['python']['median_seconds']:.9f}s native median={perf['native']['median_seconds']:.9f}s speedup={perf['speedup_python_over_native']:.3f}x")
    print(f"wrote {rel(results_dir / 'cases.json')}, {rel(results_dir / 'output.txt')}, {rel(results_dir / 'performance.json')}, {rel(results_dir / 'performance.md')}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # surface a clean CLI failure without hiding the cause
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
