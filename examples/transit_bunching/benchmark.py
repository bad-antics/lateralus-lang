#!/usr/bin/env python3
"""Repeated wall-clock comparison for the transit bunching example.

Both backends read the same pre-generated arrival file:
  examples/transit_bunching/data/arrivals_seed42.txt
The file is generated deterministically before timing and removed again if it
did not exist before the run.

Timing boundary:
  - The Lateralus source is transpiled once with `python3 -m lateralus_lang py`
    before warmup/timing. That transpile time is recorded separately as
    compile_seconds and excluded from all runtime samples.
  - Each measured sample is the wall-clock duration (time.perf_counter) of one
    subprocess run reading the identical data file.
  - Lateralus samples run the pre-transpiled Python program. In toolchain
    3.2.0 `lateralus run` also transpiles to Python and executes the generated
    program in a subprocess (`Compiler._run_python`), so these samples measure
    that Python-transpiled execution path, not an independent backend.
  - Backend order alternates each iteration to limit ordering/time-drift bias.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EXAMPLE_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXAMPLE_DIR.parents[1]
DATA_PATH = EXAMPLE_DIR / "data" / "arrivals_seed42.txt"
LTL_SRC = EXAMPLE_DIR / "transit_bunching.ltl"
REF_SRC = EXAMPLE_DIR / "transit_bunching.py"

GAPS = 100_000
SEED = 42
INTERVAL_S = 600
EXPECTED_LINE = "short_gaps=25117 longest_run=7 mean_wait_ms=400535"
RESULT_LINE_RE = re.compile(r"^short_gaps=\d+ longest_run=\d+ mean_wait_ms=\d+$")
BASELINE_NOTE = (
    "Issue #2043 did not include the original Python source. The expected values "
    "(25117 short gaps, longest run 7, mean wait 400535 ms) are the values "
    "published in the issue; transit_bunching.py is a reconstruction that "
    "reproduces them. Passing checks demonstrate self-consistency between the "
    "reconstruction and the Lateralus port and reproduction of the published "
    "numbers, not fidelity to an unavailable original source."
)
LATERALUS_PATH_NOTE = (
    "Toolchain 3.2.0 `lateralus run` transpiles the .ltl source to Python and "
    "executes the generated program in a subprocess (lateralus_lang/compiler.py: "
    "Compiler.run_file and Compiler._run_python). The Lateralus timing "
    "pre-transpiles once and runs that same generated program, so it measures "
    "the Python-transpiled execution path, not an independent native/VM backend."
)


def _env() -> dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    parts = [str(REPO_ROOT)] + ([existing] if existing else [])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return env


def _run(cmd: list[str], *, timeout: float = 120.0) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(
            f"command failed rc={proc.returncode}: {cmd!r}\nSTDERR:\n{proc.stderr}"
        )
    return elapsed, proc.stdout.strip()


def _validate_run(name: str, cmd: list[str]) -> tuple[float, str]:
    elapsed, out = _run(cmd)
    if out != EXPECTED_LINE or not RESULT_LINE_RE.match(out):
        raise RuntimeError(f"{name} output mismatch: {out!r}")
    return elapsed, out


def _prepare_dataset() -> tuple[dict[str, object], bool]:
    sys.path.insert(0, str(EXAMPLE_DIR))
    import transit_bunching as ref

    existed_before = DATA_PATH.exists()
    arrivals = ref.generate_dataset(DATA_PATH, GAPS, SEED, INTERVAL_S)
    raw = DATA_PATH.read_bytes()
    meta = {
        "path": str(DATA_PATH.relative_to(REPO_ROOT)),
        "gaps": GAPS,
        "seed": SEED,
        "scheduled_interval_s": INTERVAL_S,
        "arrivals": len(arrivals),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "generated_on_demand_and_cleaned_up": not existed_before,
    }
    return meta, existed_before


def _prepare_lateralus(build_dir: Path) -> tuple[Path, float]:
    generated = build_dir / "transit_bunching_generated.py"
    cmd = [
        sys.executable,
        "-m",
        "lateralus_lang",
        "py",
        str(LTL_SRC),
        "-o",
        str(generated),
    ]
    elapsed, _ = _run(cmd)
    if not generated.is_file():
        raise RuntimeError(f"transpile did not produce {generated}")
    return generated, elapsed


def _summarize(
    cmd: list[str],
    samples: list[float],
    output: str,
    execution_path: str,
) -> dict[str, object]:
    return {
        "command": cmd,
        "execution_path": execution_path,
        "samples_s": samples,
        "min_s": min(samples),
        "median_s": statistics.median(samples),
        "mean_s": statistics.mean(samples),
        "output": output,
    }


def _write_results_md(path: Path, results: dict[str, object]) -> None:
    meta = results["meta"]
    backends = results["backends"]
    python_b = backends["python"]
    lateralus_b = backends["lateralus"]
    n = len(python_b["samples_s"])
    order_desc = "; ".join(
        f"Run {i + 1}: {' -> '.join(order)}"
        for i, order in enumerate(meta["measurement_order"])
    )
    lines = [
        "# Transit bunching benchmark results",
        "",
        "Generated by `examples/transit_bunching/benchmark.py`.",
        "",
        "## Method",
        "",
        "- Issue: https://github.com/bad-antics/lateralus-lang/issues/2043",
        f"- Dataset: {meta['gaps']} gaps, seed {meta['seed']}, "
        f"scheduled interval {meta['scheduled_interval_s']} s",
        f"- Generated arrivals: {meta['arrivals']} "
        f"(`{meta['data_file']}`, sha256 `{meta['data_sha256']}`); generated "
        "deterministically before timing and read by both backends.",
        "- Timed region: wall-clock `time.perf_counter()` around one subprocess "
        "run of each program (process startup and data loading included).",
        "- Compilation/transpilation: the Lateralus source was transpiled once "
        "with `python3 -m lateralus_lang py` before warmup and timing. "
        f"Its time ({meta['compile_seconds']:.4f} s) is recorded separately and "
        "excluded from every runtime sample.",
        f"- Lateralus execution path: {meta['lateralus_execution_note']}",
        f"- Runs: {meta['warmup']} warmup + {meta['iterations']} measured per backend.",
        f"- Measurement order (alternated): {order_desc}.",
        f"- Environment: Python {meta['python_version']}, {meta['platform']}.",
        "",
        "## Correctness and baseline scope",
        "",
        f"- Baseline kind: {meta['baseline_note']}",
        f"- Expected published baseline: `{EXPECTED_LINE}`",
        f"- Python output: `{python_b['output']}`",
        f"- Lateralus output: `{lateralus_b['output']}`",
        f"- Match: {results['correctness']['match']}",
        f"- Published baseline reproduced: "
        f"{results['correctness']['published_baseline_reproduced']}",
        "",
        "## Runtime samples (seconds, compilation excluded)",
        "",
    ]
    header = (
        "| Backend | "
        + " | ".join(f"Run {i + 1}" for i in range(n))
        + " | Median | Min | Mean |"
    )
    sep = "|---|" + "---|" * (n + 3)
    lines.append(header)
    lines.append(sep)
    labels = (
        ("Python reference (reconstructed)", "python"),
        ("Lateralus port (Python-transpiled path, compile excluded)", "lateralus"),
    )
    for label, key in labels:
        b = backends[key]
        cells = [f"{v:.4f}" for v in b["samples_s"]]
        lines.append(
            f"| {label} | "
            + " | ".join(cells)
            + f" | {b['median_s']:.4f} | {b['min_s']:.4f} | {b['mean_s']:.4f} |"
        )
    lines += [
        "",
        "## Compile/transpile time (excluded from runtime samples)",
        "",
        f"- Lateralus transpile (`lateralus py`): {meta['compile_seconds']:.4f} s",
        "",
        "## Caveats",
        "",
        "- The reference implementation is reconstructed from the issue's "
        "published metrics; the original Python source was not provided. Results "
        "validate self-consistency and reproduction of the published numbers, not "
        "fidelity to the original source.",
        "- Lateralus timings measure the Python-transpiled execution path used by "
        "`lateralus run` in toolchain 3.2.0, not an independent native/VM backend.",
        "- These numbers describe only the recorded machine and Python runtime.",
        "- No general speedup is claimed; see results.json for raw samples.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--iterations", type=int, default=5, help="measured runs per backend")
    parser.add_argument("--warmup", type=int, default=2, help="warmup runs per backend")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=EXAMPLE_DIR,
        help="directory for results.json and results.md",
    )
    args = parser.parse_args(argv)
    if args.iterations < 1:
        parser.error("--iterations must be >= 1")
    if args.warmup < 0:
        parser.error("--warmup must be >= 0")

    data_meta, data_existed = _prepare_dataset()
    try:
        with tempfile.TemporaryDirectory(prefix="transit_bunching_") as tmp:
            generated, compile_seconds = _prepare_lateralus(Path(tmp))
            py_cmd = [
                sys.executable,
                str(REF_SRC),
                "--input",
                str(DATA_PATH),
                "--interval",
                str(INTERVAL_S),
            ]
            ltl_cmd = [sys.executable, str(generated)]
            commands = {"python": py_cmd, "lateralus": ltl_cmd}

            # Warmup: alternate backend order as well, outputs validated.
            for w in range(args.warmup):
                warmup_order = ["python", "lateralus"] if w % 2 == 0 else [
                    "lateralus",
                    "python",
                ]
                for name in warmup_order:
                    _validate_run(name, commands[name])

            samples: dict[str, list[float]] = {"python": [], "lateralus": []}
            outputs: dict[str, str] = {"python": "", "lateralus": ""}
            sample_order: list[list[str]] = []
            for i in range(args.iterations):
                order = ["python", "lateralus"] if i % 2 == 0 else [
                    "lateralus",
                    "python",
                ]
                sample_order.append(order)
                for name in order:
                    elapsed, out = _validate_run(name, commands[name])
                    samples[name].append(elapsed)
                    outputs[name] = out

            python_result = _summarize(
                py_cmd,
                samples["python"],
                outputs["python"],
                "python_reference_script",
            )
            lateralus_result = _summarize(
                ltl_cmd,
                samples["lateralus"],
                outputs["lateralus"],
                "python_transpiled_program",
            )
    finally:
        if not data_existed:
            DATA_PATH.unlink(missing_ok=True)

    # Store display-friendly relative commands in the results file.
    python_result["command"] = [
        "python3",
        "examples/transit_bunching/transit_bunching.py",
        "--input",
        data_meta["path"],
        "--interval",
        str(INTERVAL_S),
    ]
    lateralus_result["command"] = [
        "python3",
        "<build>/transit_bunching_generated.py",
        "(pre-transpiled by `python3 -m lateralus_lang py`, compile excluded)",
    ]

    match = (
        python_result["output"] == lateralus_result["output"] == EXPECTED_LINE
    )
    results = {
        "meta": {
            "issue": "https://github.com/bad-antics/lateralus-lang/issues/2043",
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "iterations": args.iterations,
            "warmup": args.warmup,
            "compile_seconds": compile_seconds,
            "timing_method": (
                "time.perf_counter around subprocess.run per measured run; "
                "transpile once before warmup and excluded from runtime samples"
            ),
            "measurement_order": sample_order,
            "measurement_order_policy": (
                "alternating by iteration (even: python then lateralus; "
                "odd: lateralus then python); warmup alternated similarly"
            ),
            "lateralus_execution_path": "python_transpiled_program",
            "lateralus_execution_note": LATERALUS_PATH_NOTE,
            "baseline_note": BASELINE_NOTE,
            "data_file": data_meta["path"],
            "data_sha256": data_meta["sha256"],
            "gaps": data_meta["gaps"],
            "seed": data_meta["seed"],
            "scheduled_interval_s": data_meta["scheduled_interval_s"],
            "arrivals": data_meta["arrivals"],
            "generated_data_cleaned_up": data_meta[
                "generated_on_demand_and_cleaned_up"
            ],
        },
        "expected": {
            "short_gaps": 25117,
            "longest_run": 7,
            "mean_wait_ms": 400535,
            "line": EXPECTED_LINE,
            "kind": "issue-published baseline reproduced by reconstructed reference",
        },
        "correctness": {
            "match": match,
            "published_baseline_reproduced": match,
            "regression_baseline": match,
        },
        "backends": {
            "python": python_result,
            "lateralus": lateralus_result,
        },
        "caveats": [
            "Reference is reconstructed from issue-published metrics; original "
            "Python source was not provided, so checks are self-consistency "
            "validation rather than fidelity verification against the original.",
            "Lateralus timings measure the Python-transpiled execution path used "
            "by lateralus run in toolchain 3.2.0, not an independent backend.",
            "Measurements describe only the recorded machine and Python runtime.",
            "No general speedup is claimed.",
        ],
    }

    out_dir = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "results.json"
    md_path = out_dir / "results.md"
    json_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    _write_results_md(md_path, results)

    print(
        f"python    median={python_result['median_s']:.4f}s "
        f"min={python_result['min_s']:.4f}s"
    )
    print(
        f"lateralus median={lateralus_result['median_s']:.4f}s "
        f"min={lateralus_result['min_s']:.4f}s"
    )
    print(f"compile (excluded)={compile_seconds:.4f}s")
    print(f"output: {python_result['output']}")
    print(f"wrote {json_path} and {md_path}")
    if not match:
        print("ERROR: outputs did not match expected baseline", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
