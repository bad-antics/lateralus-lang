"""Time the half-drop wallpaper example against its Python reference."""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples" / "half_drop_wallpaper.ltl"
REFERENCE = ROOT / "benchmarks" / "reference" / "half_drop_wallpaper.py"
COMPILER = shutil.which("cl") if os.name == "nt" else None
COMPILER = COMPILER or shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
EXPECTED = (
    (0, 0, 0),
    (1, 0, 0),
    (2, 300, 4800),
    (-1, -1, -1),
    (1, 1060, 1890),
    (2, 1380, 9220),
    (333334, 406667480, 576667820),
)
OUTPUT = "".join(f"{number}\n" for case in EXPECTED for number in case)


def build_native(source: Path, work: Path) -> Path:
    """Translate one Lateralus example and build its C output outside the repository."""
    if not COMPILER:
        raise RuntimeError("A C compiler is required (cl, cc, gcc or clang).")
    src = work / f"{source.stem}.c"
    exe = work / (source.stem + (".exe" if os.name == "nt" else ".out"))
    subprocess.run(
        [sys.executable, "-B", "-m", "lateralus_lang", "c", source, "-o", src],
        cwd=ROOT, stdout=subprocess.PIPE, check=True, timeout=120,
    )
    if Path(COMPILER).stem.lower() == "cl":
        args = ["/nologo", "/TC", "/std:c17", "/utf-8", "/O2", str(src), f"/Fe:{exe}"]
    else:
        args = ["-O2", "-std=gnu17", str(src), "-lm", "-o", str(exe)]
    subprocess.run(
        [COMPILER, *args], cwd=work, stdout=subprocess.PIPE, check=True, timeout=120,
    )
    return exe


def time_cmd(cmd: list[str]) -> float:
    """Measure a complete process in milliseconds and verify all seven answers."""
    start = time.perf_counter_ns()
    proc = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, check=True, timeout=120)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    if proc.stdout.decode("utf-8").replace("\r\n", "\n") != OUTPUT:
        raise ValueError(f"Unexpected output from {Path(cmd[0]).name}: {proc.stdout!r}")
    return round(elapsed, 4)


def main() -> None:
    """Warm both programs once, alternate seven pairs, then report the median ratio."""
    with tempfile.TemporaryDirectory() as temp:
        binary = build_native(SOURCE, Path(temp))
        commands = {"python": [sys.executable, "-B", str(REFERENCE)], "native": [str(binary)]}
        samples: dict[str, list[float]] = {name: [] for name in commands}
        for cmd in commands.values():
            time_cmd(cmd)
        for index in range(7):
            order = list(commands)
            if index % 2:
                order.reverse()
            for name in order:
                samples[name].append(time_cmd(commands[name]))

    medians = {name: median(values) for name, values in samples.items()}
    report = {
        "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        "python": platform.python_version(),
        "compiler": Path(COMPILER or "").name,
        "elapsed_ms": samples,
        "medians_ms": medians,
        "speedup": round(medians["python"] / medians["native"], 2),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
