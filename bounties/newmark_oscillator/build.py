#!/usr/bin/env python3
"""Build the Lateralus C99 port of newmark.ltl."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
LTL_SRC = HERE / "newmark.ltl"
BUILD_DIR = HERE / "build"
C_SRC = BUILD_DIR / "newmark.c"
BIN = BUILD_DIR / "newmark_c"

COMPILE_FLAGS = ["-O2", "-std=c99", "-ffp-contract=off"]


def compiler_name(cc: str | None = None) -> str:
    if cc:
        return cc
    env_cc = os.environ.get("CC")
    if env_cc:
        return env_cc
    return "gcc" if shutil.which("gcc") else "cc"


def build_env() -> dict:
    env = os.environ.copy()
    paths = [str(REPO_ROOT)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    return env


def get_commands(cc: str | None = None) -> dict:
    compiler = compiler_name(cc)
    return {
        "transpile": [
            sys.executable, "-m", "lateralus_lang", "c",
            str(LTL_SRC), "-o", str(C_SRC),
        ],
        "compile": [
            compiler, *COMPILE_FLAGS, "-o", str(BIN), str(C_SRC), "-lm",
        ],
        "cwd": str(REPO_ROOT),
    }


def ensure_binary(force: bool = True, cc: str | None = None,
                  quiet: bool = False) -> Path:
    cmds = get_commands(cc)
    if (not force and BIN.exists() and C_SRC.exists()
            and C_SRC.stat().st_mtime >= LTL_SRC.stat().st_mtime
            and BIN.stat().st_mtime >= C_SRC.stat().st_mtime):
        return BIN
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    env = build_env()
    for step_name in ("transpile", "compile"):
        cmd = cmds[step_name]
        if not quiet:
            print(f"[build] {' '.join(cmd)}")
        proc = subprocess.run(cmd, cwd=REPO_ROOT, env=env,
                              capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"{step_name} failed (rc={proc.returncode}): {detail}"
            )
        if not quiet and proc.stdout.strip():
            print(proc.stdout.strip())
    if not BIN.exists():
        raise RuntimeError(f"expected binary not produced: {BIN}")
    return BIN


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reuse", action="store_true",
                    help="reuse an up-to-date binary without rebuilding")
    ap.add_argument("--cc", default=None,
                    help="C compiler (default: $CC or gcc)")
    args = ap.parse_args()
    try:
        binary = ensure_binary(force=not args.reuse, cc=args.cc)
    except RuntimeError as exc:
        print(f"[build] ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"[build] binary: {binary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
