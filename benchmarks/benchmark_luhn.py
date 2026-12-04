"""Build and fairly time the Python reference and the native Lateralus port."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("luhn_tests", ROOT / "tests/test_luhn_batch.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def main() -> None:
    """Alternate order, validate every output, and report process wall times."""
    compiler = helpers.compiler_command()
    expected = subprocess.check_output([sys.executable, str(ROOT / "examples/luhn_batch.py")])
    timings = {"python": [], "native": []}
    with tempfile.TemporaryDirectory() as directory:
        executable = Path(directory) / ("luhn.exe" if os.name == "nt" else "luhn")
        helpers.build_native(ROOT / "examples/luhn_batch.ltl", executable)
        commands = {"python": [sys.executable, str(ROOT / "examples/luhn_batch.py")],
                    "native": [str(executable)]}
        for name in commands:
            for _ in range(2):
                if subprocess.check_output(commands[name], timeout=60) != expected:
                    raise RuntimeError(f"Output mismatch in {name} warmup")
        for repetition in range(9):
            for name in (("python", "native") if repetition % 2 == 0 else ("native", "python")):
                started = time.perf_counter()
                output = subprocess.check_output(commands[name], timeout=60)
                elapsed = time.perf_counter() - started
                if output != expected:
                    raise RuntimeError(f"Output mismatch in {name} run {repetition}")
                timings[name].append(elapsed)
    medians = {name: statistics.median(values) for name, values in timings.items()}
    data = dict(platform=platform.platform(), python=platform.python_version(),
                compiler="Zig cc" if "ziglang" in compiler else Path(compiler[0]).name,
                compiler_version=subprocess.check_output(compiler + ["--version"], text=True).splitlines()[0],
                flags=["-O2", "-std=c99"], warmups=2, measured_runs=9,
                source_sha256={name: hashlib.sha256((ROOT / "examples" / name).read_bytes()).hexdigest()
                               for name in ("luhn_batch.py", "luhn_batch.ltl")},
                timed_scope="Whole process, including startup and stdout; excluding compilation",
                workload="300000 generated valid identifiers and 300000 corrupted identifiers",
                output_sha256=hashlib.sha256(expected).hexdigest(),
                stdout=expected.decode().replace("\r\n", "\n"),
                samples_seconds=timings, median_seconds=medians,
                speedup=medians["python"] / medians["native"])
    destination = ROOT / "benchmarks/results/luhn_batch_results.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, indent=2))
    if medians["native"] >= medians["python"]:
        raise SystemExit("The native port did not beat Python; no bounty qualification claimed.")


if __name__ == "__main__":
    main()
