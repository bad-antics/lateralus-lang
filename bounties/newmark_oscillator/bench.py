#!/usr/bin/env python3
"""Repeated wall-time benchmark: standard Python reference vs Lateralus C binary."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build as build_mod  # noqa: E402
import newmark as ref  # noqa: E402


def stats(samples: list[float]) -> dict:
    return {
        "runs": len(samples),
        "samples": samples,
        "min": min(samples),
        "max": max(samples),
        "mean": statistics.mean(samples),
        "median": statistics.median(samples),
        "stdev": statistics.stdev(samples) if len(samples) > 1 else 0.0,
    }


def cmd_output(cmd: list[str], cwd: Path | None = None,
               env: dict | None = None) -> str | None:
    try:
        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                              text=True, encoding="utf-8", timeout=30)
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def cpu_model() -> str | None:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return platform.processor() or None


def sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def measure(cmd: list[str], cwd: Path, timeout: float,
            expected_stdout: bytes) -> tuple[float, bytes]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"command failed (rc={proc.returncode}): {' '.join(cmd)}\n"
            f"stderr: {stderr}"
        )
    if proc.stdout != expected_stdout:
        raise RuntimeError(
            f"output mismatch for {' '.join(cmd)}: output changed during timing"
        )
    return elapsed, proc.stdout


def write_markdown(path: Path, meta: dict, results: dict) -> None:
    py = results["python"]
    c = results["lateralus_c"]
    speedup = results["speedup_median"]
    faster = results["lateralus_c_faster"]
    lines = [
        "# Newmark Oscillator Benchmark Results",
        "",
        f"- Date (UTC): {meta['timestamp_utc']}",
        f"- Platform: {meta['platform']} ({meta['machine']})",
        f"- CPU: {meta['cpu_model']}",
        (f"- Standard Python: {meta['python_version']} (`{meta['python_executable']}`; "
         f"implementation={meta['python_implementation']}, "
         f"prefix={meta['python_prefix']}, base_prefix={meta['python_base_prefix']})")
        if meta["python_standard"] else
        (f"- Python (NOT standard: virtualenv or non-CPython; "
         f"implementation={meta['python_implementation']}, "
         f"prefix={meta['python_prefix']}, base_prefix={meta['python_base_prefix']}): "
         f"{meta['python_version']} (`{meta['python_executable']}`)"),
        f"- C compiler: {meta['compiler']['version']} (`{meta['compiler']['name']}`)",
        f"- Repo commit: {meta['repo_commit']} "
        f"(worktree dirty at measurement: {meta['repo_dirty']})",
        f"- Source sha256: newmark.py `{meta['source_sha256']['newmark.py']}` · "
        f"newmark.ltl `{meta['source_sha256']['newmark.ltl']}`",
        f"- Generated C / binary sha256: `{meta['source_sha256']['generated_c']}` / "
        f"`{meta['source_sha256']['binary']}`",
        f"- Lateralus transpile command: `{' '.join(meta['commands']['lateralus_transpile'])}`",
        f"- C compile command: `{' '.join(meta['commands']['lateralus_compile'])}`",
        f"- Run commands: Python `{' '.join(meta['commands']['python'])}` · "
        f"Lateralus C `{' '.join(meta['commands']['lateralus_c_binary'])}`",
        f"- Warmup runs: {meta['warmup']} · Measured runs: {meta['runs']} · "
        "Metric: median wall time via `time.perf_counter()` around "
        "`subprocess.run` (includes process startup, matching "
        "`benchmarks/run_benchmarks.py`)",
        f"- Output: {meta['output']['lines']} lines, Python stdout == "
        f"Lateralus C stdout: {meta['output']['byte_identical']} "
        f"(sha256 `{meta['output']['sha256']}`)",
        f"- Parameters: M={meta['config']['M']} C={meta['config']['C']} "
        f"K={meta['config']['K']} DT={meta['config']['DT']} "
        f"STEPS={meta['config']['STEPS']} AMP={meta['config']['AMP']} "
        f"OMEGA={meta['config']['OMEGA']}",
        "",
        "| Backend | Median (s) | Min (s) | Mean (s) | Stdev (s) | Runs |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Python reference (`newmark.py`) | {py['median']:.6f} | "
        f"{py['min']:.6f} | {py['mean']:.6f} | {py['stdev']:.6f} | {py['runs']} |",
        f"| Lateralus C binary (`build/newmark_c`) | {c['median']:.6f} | "
        f"{c['min']:.6f} | {c['mean']:.6f} | {c['stdev']:.6f} | {c['runs']} |",
        "",
        f"Median speedup (Python / Lateralus C): **{speedup:.2f}x**",
        "",
        "Raw samples (seconds):",
        "",
        f"- Python reference: {', '.join(f'{s:.6f}' for s in py['samples'])}",
        f"- Lateralus C binary: {', '.join(f'{s:.6f}' for s in c['samples'])}",
        "",
        f"Conclusion: compiled Lateralus C binary is "
        f"{'faster' if faster else 'NOT faster'} than the "
        f"{'standard Python' if meta['python_standard'] else 'non-standard Python'} "
        f"reference on identical inputs/outputs "
        f"({'PASS' if faster else 'FAIL'}).",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--runs", type=int, default=11)
    ap.add_argument("--no-build", action="store_true",
                    help="reuse an existing up-to-date binary")
    ap.add_argument("--cc", default=None, help="C compiler (default: $CC or gcc)")
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--json", default=str(HERE / "results" / "timing.json"))
    ap.add_argument("--md", default=str(HERE / "results" / "timing.md"))
    args = ap.parse_args()

    try:
        if args.runs < 1 or args.warmup < 0:
            raise RuntimeError("runs must be >= 1 and warmup >= 0")
        binary = build_mod.ensure_binary(
            force=not args.no_build, cc=args.cc, quiet=True
        )
        cmds = build_mod.get_commands(args.cc)
        compiler = build_mod.compiler_name(args.cc)
        py_cmd = [sys.executable, str(HERE / "newmark.py")]
        c_cmd = [str(binary)]

        py_probe = subprocess.run(py_cmd, cwd=HERE, capture_output=True,
                                  timeout=args.timeout)
        c_probe = subprocess.run(c_cmd, cwd=HERE, capture_output=True,
                                 timeout=args.timeout)
        if py_probe.returncode != 0:
            stderr = py_probe.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"python reference failed: {stderr}")
        if c_probe.returncode != 0:
            stderr = c_probe.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"lateralus binary failed: {stderr}")
        if py_probe.stdout != c_probe.stdout:
            raise RuntimeError("Python and Lateralus C outputs differ; refusing to time")
        expected = py_probe.stdout
        out_lines = [ln for ln in expected.decode("utf-8").splitlines()
                     if ln.strip() != ""]

        for _ in range(args.warmup):
            measure(py_cmd, HERE, args.timeout, expected)
            measure(c_cmd, HERE, args.timeout, expected)

        py_samples: list[float] = []
        c_samples: list[float] = []
        for i in range(args.runs):
            order = [("python", py_cmd, py_samples),
                     ("lateralus_c", c_cmd, c_samples)]
            if i % 2 == 1:
                order.reverse()
            for _, cmd, pool in order:
                elapsed, _ = measure(cmd, HERE, args.timeout, expected)
                pool.append(elapsed)

        py_stats = stats(py_samples)
        c_stats = stats(c_samples)
        speedup = py_stats["median"] / c_stats["median"]
        faster = c_stats["median"] < py_stats["median"]

        env = build_mod.build_env()
        ltl_info = cmd_output(
            [sys.executable, "-c",
             "import lateralus_lang; print(lateralus_lang.__file__); "
             "print(getattr(lateralus_lang, '__version__', ''))"],
            cwd=REPO_ROOT, env=env,
        )
        ltl_lines = (ltl_info or "").splitlines()
        compiler_ver = cmd_output([compiler, "--version"], cwd=REPO_ROOT)
        compiler_version = (compiler_ver.splitlines()[0]
                            if compiler_ver else "unknown")
        cpu = cpu_model()
        repo_commit = cmd_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT
        )
        repo_status_raw = cmd_output(
            ["git", "status", "--porcelain"], cwd=REPO_ROOT
        )
        repo_status = ([line for line in repo_status_raw.splitlines()
                        if line.strip()] if repo_status_raw else [])
        repo_dirty = (None if repo_status_raw is None
                      else bool(repo_status_raw.strip()))
        source_hashes = {
            "newmark.py": sha256_file(HERE / "newmark.py"),
            "newmark.ltl": sha256_file(build_mod.LTL_SRC),
            "build.py": sha256_file(HERE / "build.py"),
            "verify.py": sha256_file(HERE / "verify.py"),
            "bench.py": sha256_file(HERE / "bench.py"),
            "generated_c": sha256_file(build_mod.C_SRC),
            "binary": sha256_file(binary),
        }
        python_impl_obj = getattr(sys, "implementation", None)
        python_impl = getattr(python_impl_obj, "name", "unknown")
        python_prefix = sys.prefix
        python_base_prefix = getattr(sys, "base_prefix", sys.prefix)
        python_is_venv = python_prefix != python_base_prefix
        python_standard = python_impl == "cpython" and not python_is_venv
        if not python_standard:
            print("[bench] WARNING: benchmark Python is not a non-venv CPython; "
                  "report marked as non-standard", file=sys.stderr)

        meta = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_model": cpu,
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
            "python_implementation": python_impl,
            "python_prefix": python_prefix,
            "python_base_prefix": python_base_prefix,
            "python_is_venv": python_is_venv,
            "python_standard": python_standard,
            "compiler": {"name": compiler, "version": compiler_version},
            "repo_commit": repo_commit,
            "repo_dirty": repo_dirty,
            "repo_status": repo_status,
            "source_sha256": source_hashes,
            "lateralus_lang": {
                "file": ltl_lines[0] if ltl_lines else None,
                "version": ltl_lines[1] if len(ltl_lines) > 1 else None,
            },
            "cwd": str(HERE),
            "warmup": args.warmup,
            "runs": args.runs,
            "timing_method": (
                "time.perf_counter() around subprocess.run; includes "
                "process startup; matches benchmarks/run_benchmarks.py"
            ),
            "commands": {
                "python": py_cmd,
                "lateralus_transpile": cmds["transpile"],
                "lateralus_compile": cmds["compile"],
                "lateralus_c_binary": c_cmd,
            },
            "compiler_flags": list(build_mod.COMPILE_FLAGS) + ["-lm"],
            "config": {
                "M": ref.M, "C": ref.C, "K": ref.K, "DT": ref.DT,
                "U0": ref.U0, "V0": ref.V0, "AMP": ref.AMP,
                "OMEGA": ref.OMEGA, "STEPS": ref.STEPS,
                "FREE_TIMES": list(ref.FREE_TIMES),
            },
            "output": {
                "lines": len(out_lines),
                "sha256": hashlib.sha256(expected).hexdigest(),
                "byte_identical": True,
            },
        }
        results = {
            "python": py_stats,
            "lateralus_c": c_stats,
            "speedup_median": speedup,
            "lateralus_c_faster": faster,
        }
        payload = {"meta": meta, "results": results}

        json_path = Path(args.json)
        md_path = Path(args.md)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        write_markdown(md_path, meta, results)

        print(f"[bench] warmup={args.warmup} runs={args.runs}")
        print(f"[bench] python reference median={py_stats['median']:.6f}s "
              f"min={py_stats['min']:.6f}s")
        print(f"[bench] lateralus C binary median={c_stats['median']:.6f}s "
              f"min={c_stats['min']:.6f}s")
        print(f"[bench] median speedup={speedup:.2f}x")
        print(f"[bench] wrote {json_path} and {md_path}")
        if not faster:
            print("[bench] FAIL: compiled Lateralus binary is not faster than Python",
                  file=sys.stderr)
            return 1
        print("[bench] PASS: compiled Lateralus binary is faster than Python")
        return 0
    except Exception as exc:
        print(f"[bench] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
