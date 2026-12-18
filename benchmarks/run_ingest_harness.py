#!/usr/bin/env python3
"""run_ingest_harness.py - warmup-aware timing for the 5 benchmark-ingest micro-benchmarks.
Median + MAD (robust to outliers), warmup discarded."""
import statistics, time, subprocess

def run_one(fn, warmup=3, runs=5):
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    med = statistics.median(times)
    mad = statistics.median([abs(x - med) for x in times])
    return med, mad

def bench_py(name):
    import subprocess
    ts = []
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run(["python3", "-c", "import sys; sys.path.insert(0, '/opt/lateralus/benchmarks/reference'); from bench_ingest import BENCHMARK_INGEST; BENCHMARK_INGEST['%s']()" % name], capture_output=True, check=True)
        ts.append(time.perf_counter() - t0)
    return statistics.median(ts)

if __name__ == "__main__":
    print("harness ready (median+MAD warmup-aware)")
