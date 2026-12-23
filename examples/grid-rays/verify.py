"""Verify the port against hand vectors and a closed-form oracle; measure wall time."""

import argparse
import hashlib
import importlib.util
import itertools
import json
import math
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
MOD = 1_000_000_007
# Independently calculated sums, including the direction-sensitive half-slope ties.
GOLDENS = [
    ((-64, -64, -64, -64), 0),
    ((63, 63, 63, 63), 32766),
    ((-7, 5, -7, 5), 14718),
    ((0, 0, 3, 0), 67590),
    ((0, 0, 0, 3), 66054),
    ((0, 0, 3, 3), 67596),
    ((0, 0, 2, 1), 50309),
    ((2, 1, 0, 0), 50308),
    ((0, 0, 1, 2), 50053),
    ((0, 0, -1, 2), 49025),
    ((0, 0, -2, 1), 48767),
    ((0, 0, -2, -1), 48763),
    ((0, 0, -1, -2), 49019),
    ((0, 0, 1, -2), 50047),
    ((0, 0, 2, -1), 50305),
    ((-64, -64, 63, -64), 2088896),
    ((-64, -64, -64, 63), 8128),
    ((-64, -64, 63, 63), 2097024),
    ((-64, 63, 63, -64), 2097024),
]
WORKLOAD_GOLDENS = {
    0: 0, 1: 1534923, 2: 1843062, 3: 3486312, 10: 6581568,
    100: 97691550, 1000: 951973118, 10000: 887303730,
}


def closed_form_ray(x0, y0, x1, y1):
    """Sum nearest-lattice coordinates, without Bresenham's error recurrence."""
    if any(not -64 <= value <= 63 for value in (x0, y0, x1, y1)):
        raise ValueError("test coordinates must be in [-64, 63]")
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    distance, minor = max(dx, dy), min(dx, dy)
    if distance == 0:
        return (x0 + 64) * 257 + y0 + 64
    count = distance + 1
    divisor = math.gcd(distance, minor)
    ties = divisor if (distance // divisor) % 2 == 0 else 0
    major_sum = distance * count // 2
    minor_sum = (count * minor + ties) // 2
    sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
    sum_x = count * x0 + sx * (major_sum if dx >= dy else minor_sum)
    sum_y = count * y0 + sy * (minor_sum if dx >= dy else major_sum)
    return (16512 * count + 257 * sum_x + sum_y) % MOD


def reference_module():
    spec = importlib.util.spec_from_file_location("grid_rays_reference", HERE / "reference.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if sys.flags.optimize:
        raise SystemExit("verification requires assertions: do not use -O or PYTHONOPTIMIZE")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lateralus", required=True, type=Path)
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--build-dir", type=Path, default=HERE.parents[1] / "data/grid-rays-build")
    parser.add_argument("--repetitions", type=int, default=9)
    args = parser.parse_args()
    if args.repetitions < 5:
        parser.error("use at least five paired timing samples")
    build = args.build_dir.resolve()
    if build == HERE:
        parser.error("build directory must differ from the source directory")
    build.mkdir(parents=True, exist_ok=True)
    report = {"schema": "grid-rays-verification/1", "status": "running", "commands": []}
    source_hashes = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                     for name in ("reference.py", "grid_rays.ltl", "verify.py")}

    def run(command, timeout=120):
        result = subprocess.run([str(item) for item in command], capture_output=True,
                                text=True, timeout=timeout)
        report["commands"].append({"argv": [str(item) for item in command],
                                   "returncode": result.returncode,
                                   "stdout": result.stdout, "stderr": result.stderr})
        if result.returncode:
            raise RuntimeError(f"command failed: {command[0]}")
        return result.stdout

    try:
        compiler = args.lateralus.resolve()
        report["environment"] = {
            "python": sys.version, "platform": platform.system(), "machine": platform.machine(),
            "lateralus": run([compiler, "--version"]).strip(),
            "cc": run([args.cc, "--version"]).splitlines()[0],
        }
        reference = reference_module()
        for ray, expected in GOLDENS:
            assert closed_form_ray(*ray) == expected, ("hand/oracle mismatch", ray)
            assert reference.ray_checksum(*ray) == expected, ("hand/reference mismatch", ray)
        for count, expected in WORKLOAD_GOLDENS.items():
            assert reference.workload(count) == expected, ("workload golden", count)

        # Exhaustive small-grid ties plus seeded full-domain rays, independently scored.
        points = list(itertools.product((-3, -1, 0, 1, 3), repeat=2))
        rays = [start + end for start in points for end in points]
        randomizer = random.Random(20261207)
        rays += [tuple(randomizer.randrange(-64, 64) for _ in range(4)) for _ in range(256)]
        rays += [ray for ray, _ in GOLDENS]
        expected_rays = [closed_form_ray(*ray) for ray in rays]
        for ray, expected in zip(rays, expected_rays):
            assert reference.ray_checksum(*ray) == expected, ("reference/oracle mismatch", ray)
        for _ in range(100):
            ray = tuple(randomizer.randrange(-32, 33) for _ in range(4))
            a, b = randomizer.randrange(-8, 9), randomizer.randrange(-8, 9)
            shifted = (ray[0] + a, ray[1] + b, ray[2] + a, ray[3] + b)
            visits = max(abs(ray[2] - ray[0]), abs(ray[3] - ray[1])) + 1
            expected = (reference.ray_checksum(*ray) + visits * (257 * a + b)) % MOD
            assert reference.ray_checksum(*shifted) == expected, ("translation", ray)

        source = (HERE / "grid_rays.ltl").read_text()
        assert "887303730" not in source, "port must calculate, not embed, the result"
        assert source.count("fn main()") == 1, "expected one final entry point"
        run([compiler, "check", HERE / "grid_rays.ltl"])
        expected_stdout = "887303730\n"
        assert run([compiler, "run", HERE / "grid_rays.ltl"]) == expected_stdout
        native_c, native = build / "grid-rays.c", build / "grid-rays"
        run([compiler, "c", HERE / "grid_rays.ltl", "-o", native_c])
        run([args.cc, "-std=c99", "-O2", "-Werror=return-type", native_c, "-lm", "-o", native])
        assert run([native]) == expected_stdout
        assert run([sys.executable, HERE / "reference.py"]) == expected_stdout

        # Change only main: exercise the original port functions with independent inputs.
        prefix = source.split("fn main()", 1)[0]
        calls = [f"    println(ray_checksum({', '.join(map(str, ray))}))" for ray in rays]
        calls += [f"    println(workload({count}))" for count in WORKLOAD_GOLDENS]
        checks = build / "vector-checks.ltl"
        checks.write_text(prefix + "fn main() -> int {\n" + "\n".join(calls)
                          + "\n    return 0\n}\n")
        checks_c, checks_bin = build / "vector-checks.c", build / "vector-checks"
        run([compiler, "c", checks, "-o", checks_c])
        run([args.cc, "-std=c99", "-O2", "-Werror=return-type", checks_c, "-lm", "-o", checks_bin])
        actual = [int(line) for line in run([checks_bin]).splitlines()]
        assert actual == expected_rays + list(WORKLOAD_GOLDENS.values()), "native vector mismatch"
        report["checks"] = {"hand_vectors": len(GOLDENS), "native_ray_vectors": len(rays),
                            "workload_goldens": len(WORKLOAD_GOLDENS), "translation_properties": 100,
                            "independent_oracle": "closed-form coordinate sums; no error recurrence",
                            "default_stdout": expected_stdout, "cli_test_used": False}

        commands = {"python": [sys.executable, HERE / "reference.py"], "native": [native]}
        for _ in range(2):
            for command in commands.values():
                assert run(command) == expected_stdout
        timings = {name: [] for name in commands}
        order = []
        for repetition in range(args.repetitions):
            names = ("python", "native") if repetition % 2 == 0 else ("native", "python")
            order.append(list(names))
            for name in names:
                started = time.perf_counter_ns()
                output = subprocess.run([str(item) for item in commands[name]],
                                        capture_output=True, text=True, check=True, timeout=120)
                elapsed = (time.perf_counter_ns() - started) / 1e9
                assert output.stdout == expected_stdout and not output.stderr
                timings[name].append(elapsed)
        medians = {name: statistics.median(values) for name, values in timings.items()}
        report["benchmark"] = {"method": "process wall time, including startup and stdout capture; compilation excluded",
                               "workload_rays": 10000, "warmups_each": 2, "repetitions_each": args.repetitions,
                               "order": order, "samples_seconds": timings, "median_seconds": medians,
                               "process_wall_speedup": medians["python"] / medians["native"],
                               "native_faster": medians["native"] < medians["python"]}
        assert report["benchmark"]["native_faster"], "native did not beat reference wall time"
        final_hashes = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                        for name in source_hashes}
        if final_hashes != source_hashes:
            raise RuntimeError("source changed during verification; results cannot be attributed")
        report["source_sha256"] = source_hashes
        report["status"] = "passed"
    except Exception as error:
        report["status"] = "failed"
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        (build / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "checks": report["checks"],
                      "benchmark": report["benchmark"], "report": str(build / "verification.json")}, indent=2))


if __name__ == "__main__":
    main()
