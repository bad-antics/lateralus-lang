"""Build the port, compare results, and measure end-to-end process times."""

from itertools import combinations
from pathlib import Path
from statistics import median
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from schedule import best_pay, make_day
from independent import by_start, check_day, check_fixtures, fixture_source

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "schedule.ltl"
PYTHON = [sys.executable, str(ROOT / "schedule.py")]
REPO = ROOT.parents[1]
if (REPO / "lateralus_lang" / "__main__.py").is_file():
    CLI = [sys.executable, "-m", "lateralus_lang"]
    CLI_CWD = REPO
else:
    CLI = ["lateralus"] if shutil.which("lateralus") else [sys.executable, "-m", "lateralus_lang"]
    CLI_CWD = ROOT


def run(cmd: list[str]) -> str:
    """Capture output using the repository compiler when available."""
    cwd = CLI_CWD if cmd[:len(CLI)] == CLI else ROOT
    return subprocess.check_output(cmd, cwd=cwd, text=True, timeout=45).strip()


def build(path: Path, folder: Path, checked: bool = False) -> list[str]:
    """Compile one program and return its launch command."""
    cfile = folder / (path.stem + ".c")
    target = folder / path.stem
    run([*CLI, "c", str(path), "-o", str(cfile)])
    flags = ["-fsanitize=undefined,bounds", "-fno-sanitize-recover=all"] if checked else []
    run(["gcc", "-std=gnu99", "-O2", *flags, str(cfile), "-o", str(target), "-lm"])
    return [str(target)]


def oracle(jobs: list[tuple[int, int, int]]) -> list[int]:
    """Compute the exhaustive optimum for every job limit."""
    # Enumerate every subset. No binary search or dynamic programming here.
    scores = [0] * (len(jobs) + 1)
    for size in range(1, len(jobs) + 1):
        for group in combinations(jobs, size):
            if all(a[1] <= b[0] for a, b in zip(group, group[1:])):
                scores[size] = max(scores[size], sum(item[2] for item in group))
    return [max(scores[:k + 1]) for k in range(len(jobs) + 2)]


def check(folder: Path) -> None:
    """Check compiled results on fixtures and generated jobs."""
    # Replace only the entry point for per-case checks. Leave the solver intact.
    body, delim, _ = SOURCE.read_text().partition("fn main()")
    if not delim:
        raise ValueError("Missing main function")
    cases = folder / "fixtures.ltl"
    cases.write_text(fixture_source(body))
    answers = iter(map(int, run(build(cases, folder, checked=True)).splitlines()))
    fixtures = check_fixtures(answers, oracle)
    print(f"All {fixtures} fixture cases passed, including the 9 vs 12 proposal in both languages.")
    checks = folder / "cases.ltl"
    checks.write_text(body + """fn main() -> void {
    let mut seed = 1
    while seed <= 40 {
        let mut size = 0
        while size <= 10 {
            let mut cap = 0
            while cap <= size + 1 {
                let answer = best_pay(seed, size, cap)
                println(answer)
                cap = cap + 1
            }
            size = size + 1
        }
        seed = seed + 1
    }
    let mut day = 1
    while day <= 16384 {
        let value = best_pay(day, 24, 1 + day % 8)
        println(value)
        day = day + 1
    }
}
""")
    outputs = iter(map(int, run(build(checks, folder, checked=True)).splitlines()))
    count = 0
    for seed in range(1, 41):
        for size in range(11):
            jobs = make_day(seed, size)
            for limit, expected in enumerate(oracle(jobs)):
                py = best_pay(jobs, limit)
                native = next(outputs)
                if py != expected or native != expected or by_start(jobs, limit) != expected:
                    raise ValueError(f"{seed=} {size=} {limit=} {py=} {native=} {expected=}")
                count += 1
    print(f"All {count} small cases matched exhaustive subset enumeration in both languages.")
    for day in range(1, 16385):
        check_day(day, next(outputs))
    if next(outputs, None) is not None:
        raise ValueError("Unexpected extra output")
    print("All 16384 full-size cases matched the independent backward clock solver.")
    print("GCC undefined-behavior checks passed.")


def benchmark(folder: Path) -> None:
    """Measure alternating runs after an untimed build and warm-up."""
    native = build(SOURCE, folder)
    expected = run(PYTHON)
    if expected.splitlines() != ["5294354", "43385902210"] or run(native) != expected:
        raise ValueError("Checksum mismatch on warm-up")
    print("Total and checksum", *expected.splitlines())
    timings = {"Python": [], "Lateralus": []}
    for trial in range(7):
        order = [("Python", PYTHON), ("Lateralus", native)]
        if trial % 2:
            order.reverse()
        for name, cmd in order:
            t0 = time.perf_counter()
            result = run(cmd)
            elapsed = time.perf_counter() - t0
            if result != expected:
                raise ValueError(f"{name} wrong output on trial {trial}")
            timings[name].append(elapsed)
    print("Wall clock in seconds, one warm-up, seven alternating runs, build excluded.")
    for key, values in timings.items():
        print(key, *(f"{v:.6f}" for v in values), "median", f"{median(values):.6f}")
    print("Median speed ratio", round(median(timings["Python"]) / median(timings["Lateralus"]), 2))


if __name__ == "__main__":
    print(platform.system(), platform.machine(), "CPython", platform.python_version())
    print(run([*CLI, "--version"]))
    print(run(["gcc", "--version"]).splitlines()[0])
    length = len((ROOT / "schedule.py").read_text().splitlines())
    if length != 50:
        raise ValueError("The Python reference must have 50 lines")
    print("Reference length", length, "lines")
    with tempfile.TemporaryDirectory() as name:
        check(Path(name))
        benchmark(Path(name))
