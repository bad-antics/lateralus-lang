"""Check compiled storage against two independent Python implementations."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time

from reference import storage

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT / "reservoir.ltl").read_text()
DRIVER = """
fn main() -> int {
    let size = 1
    let limit = 4
    while size <= 8 {
        let code = 0
        while code < limit {
            let demand = 0
            while demand < 4 {
                let result = storage(code, demand, size, 2)
                println(result)
                demand = demand + 1
            }
            code = code + 1
        }
        limit = limit * 4
        size = size + 1
    }
    return 0
}
"""


def build(folder, name, source):
    stem = folder / name
    src, c, exe = (stem.with_suffix(ext) for ext in (".ltl", ".c", ".exe"))
    src.write_text(source)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", src, "-o", c], check=True)
    subprocess.run([sys.argv[1], "cc", "-O2", c, "-o", exe], check=True)
    return [str(exe)]


def brute(xs, demand):
    n = len(xs)
    if sum(xs) < n * demand:
        return -1
    twice = xs + xs
    return max(k * demand - sum(twice[i:i+k])
               for i in range(n) for k in range(n+1))


def verify(cmd):
    results = iter(map(int, subprocess.check_output(cmd).split()))
    count = 0
    for n in range(1, 9):
        for code in range(4**n):
            xs = [(code >> (2*i)) & 3 for i in range(n)]
            for d in range(4):
                got = next(results)
                if not got == storage(xs, d) == brute(xs, d):
                    raise ValueError((xs, d, got))
                count += 1
    if next(results, None) is not None:
        raise ValueError("extra output")
    print(count, "cases passed")


def benchmark(compiled):
    commands = [[sys.executable, str(ROOT / "reference.py")], compiled]
    times = [[], []]
    for i in range(11):
        for j in (i % 2, 1 - i % 2):
            start = time.perf_counter()
            output = subprocess.check_output(commands[j]).strip()
            elapsed = time.perf_counter() - start
            if output != b"1103749":
                raise ValueError(output)
            if i:
                times[j].append(elapsed)
    py, native = map(median, times)
    print(f"Python {py:.6f}s, native {native:.6f}s, ratio {py/native:.2f}x")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python verify.py zig")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        verify(build(folder, "cases", SOURCE.split("fn main()")[0] + DRIVER))
        benchmark(build(folder, "reservoir", SOURCE))
