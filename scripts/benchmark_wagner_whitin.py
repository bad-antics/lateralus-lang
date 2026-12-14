"""Reproduce Python/native wall-time measurements in one offline GCC container.

Run from the repository root using the project's Python environment:
    python scripts/benchmark_wagner_whitin.py --output /path/to/results.json
"""

import argparse
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def checked(command):
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=120)


def worker(trials, warmups):
    """Runs inside Docker; both processes use identical startup-inclusive timing."""
    flags = ["-O2", "-std=c99"]
    checked(["gcc", *flags, "/input/native.c", "-lm", "-o", "/tmp/native"])
    commands = {"native": ["/tmp/native"], "python": [sys.executable, "/input/reference.py"]}
    expected = [12.0, 16.0, 56750.0]

    def measure(name):
        start = time.perf_counter_ns()
        result = checked(commands[name])
        elapsed_ms = (time.perf_counter_ns() - start) / 1e6
        actual = [float(line) for line in result.stdout.splitlines()]
        if actual != expected:
            raise RuntimeError(f"{name} returned {actual}, expected {expected}")
        return elapsed_ms

    for _ in range(warmups):
        for name in commands:
            measure(name)
    samples = {name: [] for name in commands}
    for trial in range(trials):
        order = list(commands) if trial % 2 == 0 else list(reversed(commands))
        for name in order:
            samples[name].append(measure(name))
    medians = {name: statistics.median(values) for name, values in samples.items()}
    report = {
        "timing": "wall time including process startup, imports and output capture; validation excluded",
        "workload": {"periods": 250, "solver_iterations": 50, "expected_output": expected},
        "trials": trials, "warmups_per_implementation": warmups, "order": "alternating",
        "platform": platform.platform(), "machine": platform.machine(),
        "python": sys.version, "gcc": checked(["gcc", "--version"]).stdout.splitlines()[0],
        "gcc_flags": flags + ["-lm"], "samples_ms": samples, "median_ms": medians,
        "median_speedup": medians["python"] / medians["native"],
        "sha256": {name: hashlib.sha256(Path(f"/input/{name}").read_bytes()).hexdigest()
                   for name in ("reference.py", "native.c", "port.ltl")},
    }
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=10)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.trials < 2 or args.warmups < 0:
        parser.error("--trials must be >= 2 and --warmups must be >= 0")
    if args.worker:
        worker(args.trials, args.warmups)
        return

    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from lateralus_lang.compiler import Compiler, Target

    result = Compiler().compile_file(str(root / "examples/wagner_whitin.ltl"), target=Target.C)
    if not result.ok:
        raise RuntimeError(result.errors)
    with tempfile.TemporaryDirectory(prefix="wagner-benchmark-") as directory:
        staging = Path(directory)
        (staging / "native.c").write_bytes(result.c_src.encode("utf-8"))
        for source, destination in [
            (root / "examples/wagner_whitin.py", "reference.py"),
            (root / "examples/wagner_whitin.ltl", "port.ltl"),
            (Path(__file__), "benchmark.py"),
        ]:
            normalized = source.read_text(encoding="utf-8").replace("\r\n", "\n")
            (staging / destination).write_bytes(normalized.encode("utf-8"))
        completed = checked([
            "docker", "run", "--rm", "--pull=never", "--network", "none", "--read-only",
            "--tmpfs", "/tmp:exec", "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{staging}:/input:ro", "gcc:14", "python3", "/input/benchmark.py",
            "--worker", "--trials", str(args.trials), "--warmups", str(args.warmups),
        ])
        report = json.loads(completed.stdout)
    report["docker_image"] = "gcc:14"
    report["docker_image_id"] = checked(["docker", "image", "inspect", "gcc:14", "--format", "{{.Id}}"]).stdout.strip()
    rendered = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
