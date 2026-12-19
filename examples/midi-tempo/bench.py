"""Compare reference.py against the compiled Lateralus port.

Both processes read the same deterministic workload from stdin; only the
process type differs.  Compilation is outside the timed runs.
"""
import os
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RUNS = int(os.environ.get("RUNS", "5"))
WORK = os.path.join(HERE, ".bench")
BIN = os.path.join(WORK, "midi_tempo")
SRC = os.path.join(HERE, "midi_tempo.ltl")
C = os.path.join(WORK, "midi_tempo.c")


def workload():
    return subprocess.run([sys.executable, os.path.join(HERE, "gen.py")],
                          capture_output=True, text=True, check=True).stdout


def run(cmd, data):
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, input=data, capture_output=True, text=True,
                          check=True, cwd=HERE)
    return time.perf_counter() - t0, proc.stdout


def main():
    os.makedirs(WORK, exist_ok=True)
    data = workload()
    open(os.path.join(WORK, "input.txt"), "w").write(data)

    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", SRC, "-o", C],
                   check=True, cwd=ROOT, stdout=subprocess.DEVNULL,
                   env=dict(os.environ, PYTHONPATH=ROOT))
    subprocess.run(["gcc", "-O2", "-o", BIN, C], check=True)

    ref_times, ref_out = [], None
    nat_times, nat_out = [], None
    for _ in range(RUNS):
        dt, ref_out = run([sys.executable, os.path.join(HERE, "reference.py")], data)
        ref_times.append(dt)
        dt, nat_out = run([BIN], data)
        nat_times.append(dt)

    if ref_out != nat_out:
        print("OUTPUT MISMATCH", file=sys.stderr)
        return 1
    print("outputs match:", len(nat_out.splitlines()), "notes")
    print("python median: %.4fs" % statistics.median(ref_times))
    print("native median: %.4fs" % statistics.median(nat_times))
    print("speedup: %.1fx" % (statistics.median(ref_times) / statistics.median(nat_times)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
