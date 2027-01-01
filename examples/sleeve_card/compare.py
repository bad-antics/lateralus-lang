"""Check the sleeve port and compare wall time. SPDX-License-Identifier: MIT"""

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

from sleeve import schedule

HERE = Path(__file__).resolve().parent
COUNTS = (0, 1, 2, 4, 5, 14, 17, 38, 46, 99, 132)
HEIGHTS = (-1, 0, 1, 2, 3, 4, 5, 6, 19, 20, 27, 43, 117, 131, 200)
ROUNDS = 9
BATCH = 8192


def oracle(start: int, target: int, rows: int) -> list[int]:
    """Scan eligible rows, crossing section midpoints one at a time."""
    rights = range(1, rows + 1, 2)
    distance = abs(start - target)
    pairs = distance // 2
    if rows < 0 or min(start, target) < 2 or distance % 2 or pairs > len(rights):
        return [-1]
    count = start
    midpoint = len(rights)
    card = [pairs]
    for boundary, row in enumerate(rights, start=1):
        if 2 * boundary * pairs > midpoint:
            count += 2 if target > start else -2
            card.extend((row, count))
            midpoint += 2 * len(rights)
    if count != target or len(card) != 1 + 2 * pairs:
        raise AssertionError("invalid reference card")
    return card


def build(folder: Path, cc: str, stem: str, source: str) -> Path:
    """Build the unmodified C output from the project's CLI."""
    path = folder / stem
    path.with_suffix(".ltl").write_text(source, encoding="utf-8")
    code = str(path.with_suffix(".c"))
    subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "c", str(path) + ".ltl", "-o", code],
        check=True,
    )
    exe = path.with_suffix(".exe") if os.name == "nt" else path
    command = [cc, "cc"] if Path(cc).stem.lower() == "zig" else [cc]
    subprocess.run(command + ["-O2", "-std=c99", code, "-o", str(exe)], check=True)
    return exe


def run(command: list[str]) -> tuple[float, bytes]:
    """Count process startup, output, and exit. Check the bytes outside the timer."""
    begin = time.perf_counter()
    output = subprocess.check_output(command)
    elapsed = time.perf_counter() - begin
    return elapsed, output.replace(b"\r\n", b"\n")


def check(folder: Path, cc: str, source: str, core: str) -> None:
    """Exercise the shipped entry point, both native checks and a small grid."""
    example = build(folder, cc, "demo", source)
    demo = b"4\n3\n40\n7\n42\n13\n44\n17\n46\n"
    for command in ([str(example)], [sys.executable, str(HERE / "sleeve.py")]):
        if run(command)[1] != demo:
            raise AssertionError("demo output mismatch")
    # Generate a separate native call for each input triple.
    lines = ["fn main() -> void {", "    println(test_centers())",
             "    println(test_boundaries())"]
    expected = ["true", "true"]
    for start in COUNTS:
        for target in COUNTS:
            for height in HEIGHTS:
                card = oracle(start, target, height)
                if list(schedule(start, target, height)) != card:
                    raise AssertionError((start, target, height))
                lines.append(f"    print_card({start}, {target}, {height})")
                expected.extend(map(str, card))
    lines.append("}")
    grid = build(folder, cc, "grid", core + "\n".join(lines))
    actual = run([str(grid)])[1].decode("ascii").splitlines()
    if expected != actual:
        index = next((i for i, v in enumerate(zip(actual, expected)) if v[0] != v[1]),
                     min(len(expected), len(actual)))
        raise AssertionError(f"native grid differs on output line {index + 1}")
    print(f"Demo, native tests and {len(COUNTS)**2 * len(HEIGHTS)} cards passed")


def benchmark(folder: Path, cc: str, core: str) -> None:
    """Use distinct process invocations, the same workload and a warm filesystem."""
    batch = core + f"""fn main() -> void {{
    let mut i = 0
    while i < {BATCH} {{
        print_card(40 + i % 19, 96 - i % 17, 96 + i % 41)
        i = i + 1
    }}
}}
"""
    exe = build(folder, cc, "sweep", batch)
    driver = (
        "from sleeve import print_card\n"
        f"for i in range({BATCH}):\n"
        "    print_card(40 + i % 19, 96 - i % 17, 96 + i % 41)\n"
    )
    commands = {"python": [sys.executable, "-c", driver], "native": [str(exe)]}
    expected = run(commands["python"])[1]
    if run(commands["native"])[1] != expected:
        raise AssertionError("warmup mismatch")
    times: dict[str, list[float]] = {"python": [], "native": []}
    for trial in range(ROUNDS):
        for name in (list(commands) if trial % 2 == 0 else list(reversed(commands))):
            elapsed, actual = run(commands[name])
            if actual != expected:
                raise AssertionError(f"output mismatch in {name} trial {trial + 1}")
            times[name].append(elapsed)
    print(f"Matched {BATCH} cards, {len(expected)} bytes after LF normalization")
    for name, samples in times.items():
        print(name, [round(s, 5) for s in samples], "median seconds", round(median(samples), 5))
    print(f"Python / native median = {median(times['python']) / median(times['native']):.2f}x")


def main() -> None:
    """Run from a checkout containing the compiler, or after pip install -e ."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default="cc", help="C99 compiler executable, or zig")
    args = parser.parse_args()
    os.chdir(HERE)
    source = (HERE / "sleeve.ltl").read_text(encoding="utf-8")
    core, marker, _ = source.partition("fn main() -> void {")
    if not marker:
        raise ValueError("entry point missing")
    with tempfile.TemporaryDirectory(prefix="sleeve_") as tmp:
        check(Path(tmp), args.cc, source, core)
        benchmark(Path(tmp), args.cc, core)


if __name__ == "__main__":
    main()
