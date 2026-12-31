# ===============================================================
# Lateralus Profiler & Performance Telemetry
# ===============================================================

import time
import functools
import sys
import tracemalloc
from typing import Callable, Any, Dict, List, Optional

class ProfileResult:
    """Contains the results of a profiled Lateralus execution block."""
    def __init__(
        self,
        file: str,
        total_time: float,
        peak_memory_mb: float,
        call_count: int,
        function_stats: List[Dict[str, Any]]
    ):
        self.file = file
        self.total_time = total_time
        self.peak_memory_mb = peak_memory_mb
        self.call_count = call_count
        self.function_stats = function_stats

    def summary(self) -> str:
        """Generates a human-readable performance summary report."""
        lines = [
            f"=== Lateralus Profiler Report ===",
            f"Target:      {self.file}",
            f"Total Time:  {self.total_time:.4f}s",
            f"Peak Memory: {self.peak_memory_mb:.2f} MB",
            f"Total Calls: {self.call_count}",
            f"",
            f"{'Function':<40} {'Calls':>8} {'TotTime(s)':>12} {'CumTime(s)':>12}",
            f"{'-' * 40} {'-' * 8} {'-' * 12} {'-' * 12}"
        ]

        # Determine column width dynamically based on the longest function name, minimum 40
        max_label_len = 40
        for stat in self.function_stats:
            name = stat.get('name', 'unknown')
            if len(name) > max_label_len:
                max_label_len = len(name)

        # Re-generate header line with the adaptive width
        header_func = f"{'Function':<{max_label_len}}"
        header_calls = f"{'Calls':>8}"
        header_tottime = f"{'TotTime(s)':>12}"
        header_cumtime = f"{'CumTime(s)':>12}"
        
        lines[6] = f"{header_func} {header_calls} {header_tottime} {header_cumtime}"
        lines[7] = f"{'-' * max_label_len} {'-' * 8} {'-' * 12} {'-' * 12}"

        for stat in self.function_stats:
            name = stat.get('name', 'unknown')
            calls = stat.get('calls', 0)
            tottime = stat.get('tottime', 0.0)
            cumtime = stat.get('cumtime', 0.0)
            
            lines.append(f"{name:<{max_label_len}} {calls:>8d} {tottime:>12.4f} {cumtime:>12.4f}")

        return "\n".join(lines)


class Profiler:
    """Runtime profiler for tracking execution time and memory usage in Lateralus code."""
    def __init__(self, filename: str = "<string>"):
        self.filename = filename
        self.function_stats: Dict[str, Dict[str, Any]] = {}
        self.total_calls = 0
        self._start_time = 0.0
        self._active = False

    def __enter__(self) -> 'Profiler':
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.stop()

    def start(self) -> None:
        tracemalloc.start()
        self._start_time = time.perf_counter()
        self._active = True

    def stop(self) -> ProfileResult:
        elapsed = time.perf_counter() - self._start_time
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        self._active = False

        stats_list = list(self.function_stats.values())
        stats_list.sort(key=lambda x: x['tottime'], reverse=True)

        return ProfileResult(
            file=self.filename,
            total_time=elapsed,
            peak_memory_mb=peak / (1024 * 1024),
            call_count=self.total_calls,
            function_stats=stats_list
        )

    def profile_call(self, name: str, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        self.total_calls += 1
        
        if name not in self.function_stats:
            self.function_stats[name] = {
                'name': name,
                'calls': 0,
                'tottime': 0.0,
                'cumtime': 0.0
            }

        try:
            result = func(*args, **kwargs)
            duration = time.perf_counter() - start
            self.function_stats[name]['calls'] += 1
            self.function_stats[name]['tottime'] += duration
            self.function_stats[name]['cumtime'] += duration
            return result
        except Exception as e:
            duration = time.perf_counter() - start
            self.function_stats[name]['calls'] += 1
            self.function_stats[name]['tottime'] += duration
            self.function_stats[name]['cumtime'] += duration
            raise e

def profile(name: Optional[str] = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator to profile a Lateralus Python bridge function."""
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        func_name = name or func.__qualname__
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            duration = time.perf_counter() - start
            return func(*args, **kwargs)
        return wrapper
    return decorator