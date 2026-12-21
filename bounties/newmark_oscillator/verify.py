#!/usr/bin/env python3
"""Reproducible verification for newmark.py and the Lateralus C port."""
from __future__ import annotations

import argparse
import hashlib
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build as build_mod  # noqa: E402
import newmark as ref  # noqa: E402

N_VALUES = 9
DEFAULT_ABS_TOL = 1e-4
DEFAULT_REL_TOL = 1e-4


def exact_free(t: float, u0: float, v0: float) -> tuple[float, float]:
    """Analytical free response of m u'' + c u' + k u = 0 (underdamped)."""
    m, c, k = ref.M, ref.C, ref.K
    alpha = c / (2.0 * m)
    wd = math.sqrt(k / m - alpha * alpha)
    b = (v0 + alpha * u0) / wd
    env = math.exp(-alpha * t)
    ct = math.cos(wd * t)
    st = math.sin(wd * t)
    u = env * (u0 * ct + b * st)
    v = env * (v0 * ct - (u0 * wd + alpha * b) * st)
    return u, v


def exact_forced(t: float, u0: float, v0: float) -> tuple[float, float]:
    """Analytical response of m u'' + c u' + k u = AMP sin(OMEGA t)."""
    m, c, k = ref.M, ref.C, ref.K
    alpha = c / (2.0 * m)
    wd = math.sqrt(k / m - alpha * alpha)
    omega = ref.OMEGA
    amp_over_m = ref.AMP / m
    d = k / m - omega * omega
    l = (c / m) * omega
    den = d * d + l * l
    a = d * amp_over_m / den
    b = -l * amp_over_m / den
    c1 = u0 - b
    c2 = (v0 - a * omega + alpha * c1) / wd
    env = math.exp(-alpha * t)
    ct = math.cos(wd * t)
    st = math.sin(wd * t)
    u = env * (c1 * ct + c2 * st) + a * math.sin(omega * t) + b * math.cos(omega * t)
    v = (env * ((-alpha * c1 + wd * c2) * ct - (alpha * c2 + wd * c1) * st)
         + a * omega * math.cos(omega * t) - b * omega * math.sin(omega * t))
    return u, v


def parse_values(stdout: str, who: str) -> list[float]:
    lines = [line.strip() for line in stdout.splitlines() if line.strip() != ""]
    if len(lines) != N_VALUES:
        raise RuntimeError(
            f"{who}: expected {N_VALUES} output lines, got {len(lines)}"
        )
    values = []
    for idx, line in enumerate(lines, 1):
        try:
            value = float(line)
        except ValueError as exc:
            raise RuntimeError(f"{who}: line {idx} is not numeric: {line!r}") from exc
        if not math.isfinite(value):
            raise RuntimeError(f"{who}: line {idx} is not finite: {line!r}")
        values.append(value)
    return values


def run_cmd(cmd: list[str], cwd: Path, env: dict | None = None,
            timeout: float = 180.0) -> str:
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(
            f"command failed (rc={proc.returncode}): {' '.join(cmd)}\n"
            f"stderr: {proc.stderr.strip()}"
        )
    return proc.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", default=None,
                    help="path to compiled Lateralus C binary")
    ap.add_argument("--rebuild", action="store_true",
                    help="force rebuild of the Lateralus C binary")
    ap.add_argument("--check-run", action="store_true",
                    help="also compare `lateralus run newmark.ltl` numerically")
    ap.add_argument("--abs-tol", type=float, default=DEFAULT_ABS_TOL)
    ap.add_argument("--rel-tol", type=float, default=DEFAULT_REL_TOL)
    ap.add_argument("--log", default=str(HERE / "results" / "verification.txt"),
                    help="report output path (default: results/verification.txt)")
    args = ap.parse_args()

    report: list[str] = []

    def emit(line: str = "") -> None:
        report.append(line)
        print(line)

    try:
        binary = (Path(args.binary).resolve() if args.binary
                  else build_mod.ensure_binary(force=args.rebuild, quiet=True))
        emit("=== Newmark oscillator verification ===")
        emit(f"Python reference: {HERE / 'newmark.py'}")
        emit(f"Lateralus C binary: {binary}")
        emit(f"Parameters: M={ref.M} C={ref.C} K={ref.K} DT={ref.DT} "
             f"STEPS={ref.STEPS} FREE_TIMES={ref.FREE_TIMES}")
        emit()

        py_proc = subprocess.run([sys.executable, str(HERE / "newmark.py")],
                                 cwd=HERE, capture_output=True, timeout=180)
        if py_proc.returncode != 0:
            stderr = py_proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"python reference failed: {stderr}")
        c_proc = subprocess.run([str(binary)], cwd=HERE, capture_output=True,
                                timeout=180)
        if c_proc.returncode != 0:
            stderr = c_proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"lateralus binary failed: {stderr}")

        py_raw = py_proc.stdout
        c_raw = c_proc.stdout
        py_vals = parse_values(py_raw.decode("utf-8"), "python reference")
        c_vals = parse_values(c_raw.decode("utf-8"), "lateralus C binary")

        exact_stdout = py_raw == c_raw
        max_cross_diff = max(abs(a - b) for a, b in zip(py_vals, c_vals))
        digest = hashlib.sha256(py_raw).hexdigest()
        emit(f"Output contract: {N_VALUES} lines each, sha256={digest}")
        emit(f"Python stdout == C stdout (byte-identical): "
             f"{'PASS' if exact_stdout else 'FAIL'}")
        emit(f"Max numeric difference across all {N_VALUES} values: {max_cross_diff:.17g}")
        emit()

        emit("Free response vs analytical solution:")
        emit(f"{'t_end':>7} {'comp':>7} {'exact':>21} {'numeric':>21} "
             f"{'abs_err':>11} {'rel_err':>11}")
        max_abs_all = 0.0
        max_rel_all = 0.0
        max_abs_py = 0.0
        max_abs_c = 0.0
        for idx, t_end in enumerate(ref.FREE_TIMES):
            steps = int(round(t_end / ref.DT))
            t = steps * ref.DT
            ex_u, ex_v = exact_free(t, 1.0, 0.0)
            for comp, vals, bucket_is_py in (
                ("python", py_vals, True),
                ("lateralus_c", c_vals, False),
            ):
                num_u = vals[2 * idx]
                num_v = vals[2 * idx + 1]
                for label, exact, num in (("u", ex_u, num_u), ("v", ex_v, num_v)):
                    abs_err = abs(num - exact)
                    rel_err = abs_err / max(abs(exact), 1e-12)
                    max_abs_all = max(max_abs_all, abs_err)
                    max_rel_all = max(max_rel_all, rel_err)
                    if bucket_is_py:
                        max_abs_py = max(max_abs_py, abs_err)
                    else:
                        max_abs_c = max(max_abs_c, abs_err)
                    emit(f"{t:7.2f} {comp + '.' + label:>7} {exact:21.14g} "
                         f"{num:21.14g} {abs_err:11.3e} {rel_err:11.3e}")
        emit()
        emit(f"Max abs error (python):      {max_abs_py:.6e}")
        emit(f"Max abs error (lateralus_c): {max_abs_c:.6e}")
        emit(f"Max abs error (both):        {max_abs_all:.6e}  (tol {args.abs_tol:.1e})")
        emit(f"Max rel error (both):        {max_rel_all:.6e}  (tol {args.rel_tol:.1e})")
        free_pass = (max_abs_all <= args.abs_tol and
                     max_rel_all <= args.rel_tol)
        emit(f"Free response tolerance:     {'PASS' if free_pass else 'FAIL'}")
        emit()

        emit("Forced response vs analytical solution (t=STEPS*DT):")
        emit(f"{'t_end':>7} {'comp':>7} {'exact':>21} {'numeric':>21} "
             f"{'abs_err':>11} {'rel_err':>11}")
        t_forced = ref.STEPS * ref.DT
        ex_fu, ex_fv = exact_forced(t_forced, ref.U0, ref.V0)
        max_abs_forced = 0.0
        max_rel_forced = 0.0
        for comp, vals in (("python", py_vals), ("lateralus_c", c_vals)):
            num_u = vals[6]
            num_v = vals[7]
            for label, exact, num in (("u", ex_fu, num_u), ("v", ex_fv, num_v)):
                abs_err = abs(num - exact)
                rel_err = abs_err / max(abs(exact), 1e-12)
                max_abs_forced = max(max_abs_forced, abs_err)
                max_rel_forced = max(max_rel_forced, rel_err)
                emit(f"{t_forced:7.2f} {comp + '.' + label:>7} "
                     f"{exact:21.14g} {num:21.14g} "
                     f"{abs_err:11.3e} {rel_err:11.3e}")
        emit()
        emit(f"Max abs error (forced):      {max_abs_forced:.6e}  "
             f"(tol {args.abs_tol:.1e})")
        emit(f"Max rel error (forced):      {max_rel_forced:.6e}  "
             f"(tol {args.rel_tol:.1e})")
        forced_pass = (max_abs_forced <= args.abs_tol and
                       max_rel_forced <= args.rel_tol)
        emit(f"Forced response tolerance:   {'PASS' if forced_pass else 'FAIL'}")
        emit()

        run_pass = True
        if args.check_run:
            emit("Optional interpreter check (lateralus run):")
            env = build_mod.build_env()
            run_out = run_cmd(
                [sys.executable, "-m", "lateralus_lang", "run",
                 str(HERE / "newmark.ltl")],
                cwd=REPO_ROOT, env=env,
            )
            run_vals = parse_values(run_out, "lateralus run")
            run_diff = max(abs(a - b) for a, b in zip(py_vals, run_vals))
            run_pass = run_diff <= 1e-12
            emit(f"Max numeric difference vs python reference: {run_diff:.17g} "
                 f"(tol 1e-12): {'PASS' if run_pass else 'FAIL'}")
            emit()

        passed = exact_stdout and free_pass and forced_pass and run_pass
        emit(f"RESULT: {'PASS' if passed else 'FAIL'}")
        log_path = Path(args.log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("\n".join(report) + "\n", encoding="utf-8")
        return 0 if passed else 1
    except Exception as exc:
        emit(f"ERROR: {exc}")
        emit("RESULT: FAIL")
        try:
            log_path = Path(args.log)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text("\n".join(report) + "\n", encoding="utf-8")
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
