"""
Benchmark comparison: Python vs Lateralus observing windows intersection

Measures wall-time performance of the three-way timeline intersection algorithm.
"""
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from observing_windows import intersect_three_timelines


def generate_test_data(num_intervals=1000):
    """Generate test timelines with many intervals."""
    darkness = []
    visibility = []
    equipment = []
    
    # Create interleaved intervals
    for i in range(num_intervals):
        start = i * 10.0
        darkness.append((start, start + 8.0))
        visibility.append((start + 1.0, start + 7.0))
        equipment.append((start + 2.0, start + 6.0))
    
    return darkness, visibility, equipment


def benchmark_python():
    """Benchmark Python implementation."""
    darkness, visibility, equipment = generate_test_data(1000)
    
    start = time.perf_counter()
    result = intersect_three_timelines(darkness, visibility, equipment)
    elapsed = time.perf_counter() - start
    
    return elapsed, len(result)


def benchmark_lateralus():
    """Benchmark Lateralus implementation via compiled Python."""
    from lateralus_lang.compiler import Compiler, Target
    
    ltl_path = Path(__file__).parent / "examples" / "observing_windows.ltl"
    source = ltl_path.read_text()
    
    compiler = Compiler()
    result = compiler.compile_source(source, target=Target.PYTHON, filename="observing_windows.ltl")
    
    if not result.ok:
        return None, 0
    
    # Execute the compiled Python code
    python_code = result.python_src
    
    # Create a namespace and execute
    namespace = {}
    exec(python_code, namespace)
    
    # Generate test data
    darkness, visibility, equipment = generate_test_data(1000)
    
    # Time the intersect_three function
    start = time.perf_counter()
    intersect_fn = namespace.get('intersect_three')
    if intersect_fn:
        lat_result = intersect_fn(darkness, visibility, equipment)
        elapsed = time.perf_counter() - start
        return elapsed, len(lat_result)
    
    return None, 0


def main():
    print("=" * 60)
    print("Observing Windows Intersection - Performance Benchmark")
    print("=" * 60)
    print()
    
    # Warm up
    print("Warming up...")
    for _ in range(3):
        benchmark_python()
    print()
    
    # Benchmark Python
    print("Benchmarking Python implementation...")
    py_times = []
    py_count = 0
    for _ in range(10):
        elapsed, count = benchmark_python()
        py_times.append(elapsed)
        py_count = count
    
    py_avg = sum(py_times) / len(py_times)
    py_min = min(py_times)
    print(f"  Python: avg={py_avg*1000:.3f}ms, min={py_min*1000:.3f}ms")
    print(f"  Result count: {py_count} intervals")
    print()
    
    # Benchmark Lateralus
    print("Benchmarking Lateralus implementation...")
    lat_time, lat_count = benchmark_lateralus()
    
    if lat_time is not None:
        print(f"  Lateralus: {lat_time*1000:.3f}ms")
        print(f"  Result count: {lat_count} intervals")
        print()
        
        # Calculate speedup
        if lat_time > 0:
            speedup = py_avg / lat_time
            print(f"Speedup: {speedup:.2f}x")
            
            if speedup > 1.0:
                print("✓ Lateralus is faster")
            else:
                print("✗ Python is faster")
    else:
        print("  Lateralus benchmark failed (compilation error)")
    
    print()
    print("=" * 60)
    print("Benchmark complete")
    print("=" * 60)


if __name__ == "__main__":
    main()
