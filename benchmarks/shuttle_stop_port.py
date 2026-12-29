#!/usr/bin/env python3
"""Port check for examples/shuttle_stop.ltl: correctness and wall time.

Small rows are compared against the Python reference one by one; one large
row is generated inside each program and timed.

    python3 benchmarks/shuttle_stop_port.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "examples" / "shuttle_stop.ltl"
REFERENCE = ROOT / "examples" / "shuttle_stop_reference.py"
ROWS = 300
LONG_STOPS = 1500
RUNS = 3


def build(calls: list[tuple[str, int]]) -> Path:
    body = PORT.read_text().split("fn main()")[0]
    lines = []
    for i, (row, k) in enumerate(calls):
        lines.append(f"    let row{i}: list = {row}")
        lines.append(f"    let pick{i} = best_stop(row{i})")
        lines.append(f"    println(str(pick{i}[0]) + \":\" + str(pick{i}[1]))")
    program = body + "\nfn main() {\n" + "\n".join(lines) + "\n}\n"
    out = Path(tempfile.mkdtemp()) / "shuttle_stop"
    src = out.with_suffix(".ltl")
    csrc = out.with_suffix(".c")
    src.write_text(program)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)
    return out


def run_port(binary: Path) -> list[str]:
    text = subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout
    return text.split()


def run_reference(counts: list[int]) -> str:
    text = subprocess.run(
        [sys.executable, str(REFERENCE), "--stdin"],
        input="\n".join(map(str, counts)) + "\n",
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    index, cost = text.split()
    return f"{index}:{cost}"


def time_it(fn) -> float:
    best = float("inf")
    for _ in range(RUNS):
        start = time.perf_counter()
        fn()
        best = min(best, (time.perf_counter() - start) * 1000)
    return best


def main() -> int:
    if not PORT.exists():
        print(f"missing {PORT}")
        return 1

    rows = [[(n * 7 + j * 3) % 5 for j in range(n % 19)] for n in range(ROWS)]
    binary = build([(str(r), 0) for r in rows])
    answers = run_port(binary)
    for n, (row, got) in enumerate(zip(rows, answers)):
        want = run_reference(row)
        if got != want:
            print(f"MISMATCH at row {n}: want {want}, got {got}")
            return 1
    print(f"correctness: {ROWS}/{ROWS} rows agree between the port and the reference")

    body = PORT.read_text().split("fn main()")[0]
    program = body + f"""
fn main() {{
    let mut s = 42
    let mut row: list = []
    for _ in range(0, {LONG_STOPS}) {{
        s = (s * 1103515245 + 12345) % 2147483648
        row = push(row, s % 5)
    }}
    let pick = best_stop(row)
    println(str(pick[0]) + ":" + str(pick[1]))
}}
"""
    out = Path(tempfile.mkdtemp()) / "shuttle_stop_long"
    src = out.with_suffix(".ltl")
    csrc = out.with_suffix(".c")
    src.write_text(program)
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(src), "-o", str(csrc)], check=True)
    subprocess.run(["cc", "-O2", str(csrc), "-o", str(out), "-lm"], check=True)

    sys.path.insert(0, str(ROOT / "examples"))
    import shuttle_stop_reference as ref  # noqa: E402

    def python_long() -> str:
        s = 42
        row = []
        for _ in range(LONG_STOPS):
            s = (s * 1103515245 + 12345) % 2147483648
            row.append(s % 5)
        index, cost = ref.best_stop(row)
        return f"{index}:{cost}"

    port_answer = run_port(out)[0]
    py_answer = python_long()
    if port_answer != py_answer:
        print(f"MISMATCH on the long row: port {port_answer}, reference {py_answer}")
        return 1

    ref_ms = time_it(python_long)
    port_ms = time_it(lambda: run_port(out))
    print(f"{LONG_STOPS} stops: reference {ref_ms:.1f} ms, port {port_ms:.1f} ms, {ref_ms / port_ms:.1f}x faster")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
