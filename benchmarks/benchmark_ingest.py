#!/usr/bin/env python3
"""
Benchmark Ingestion and Reporting Pipeline for Lateralus Language.
Parses raw benchmark outputs, calculates performance metrics, and generates reports.
"""

import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Union


class BenchmarkIngester:
    """Ingests, analyzes, and outputs benchmark results."""

    def __init__(self, raw_data: Union[str, Dict[str, Any], List[Dict[str, Any]]]):
        if isinstance(raw_data, str):
            self.data = json.loads(raw_data)
        else:
            self.data = raw_data

    def process(self) -> Dict[str, Any]:
        """Process raw benchmark entries and compute summary statistics."""
        benchmarks = self._extract_benchmarks()
        processed_results = {}

        for name, values in benchmarks.items():
            if not values:
                continue
            sorted_vals = sorted(values)
            n = len(sorted_vals)
            processed_results[name] = {
                "count": n,
                "min": sorted_vals[0],
                "max": sorted_vals[-1],
                "mean": statistics.mean(sorted_vals),
                "median": statistics.median(sorted_vals),
                "p95": self._percentile(sorted_vals, 95),
                "p99": self._percentile(sorted_vals, 99),
                "stdev": statistics.stdev(sorted_vals) if n > 1 else 0.0,
            }

        return {
            "version": 1,
            "total_benchmarks": len(processed_results),
            "results": processed_results,
        }

    def _extract_benchmarks(self) -> Dict[str, List[float]]:
        benchmarks: Dict[str, List[float]] = {}
        
        items = self.data if isinstance(self.data, list) else self.data.get("benchmarks", [])
        
        for item in items:
            name = item.get("name") or item.get("benchmark")
            time_val = item.get("time") or item.get("duration") or item.get("value")
            
            if name and time_val is not None:
                if name not in benchmarks:
                    benchmarks[name] = []
                benchmarks[name].append(float(time_val))
                
        return benchmarks

    @staticmethod
    def _percentile(sorted_data: List[float], percentile: float) -> float:
        if not sorted_data:
            return 0.0
        k = (len(sorted_data) - 1) * (percentile / 100.0)
        f = int(k)
        c = min(f + 1, len(sorted_data) - 1)
        if f == c:
            return sorted_data[int(k)]
        d0 = sorted_data[f] * (c - k)
        d1 = sorted_data[c] * (k - f)
        return d0 + d1


def main() -> int:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if not path.exists():
            print(f"Error: Benchmark file not found: {path}", file=sys.stderr)
            return 1
        raw_content = path.read_text(encoding="utf-8")
    else:
        raw_content = sys.stdin.read()

    if not raw_content.strip():
        print("Error: No benchmark data provided.", file=sys.stderr)
        return 1

    try:
        ingester = BenchmarkIngester(raw_content)
        report = ingester.process()
        print(json.dumps(report, indent=2))
        return 0
    except Exception as e:
        print(f"Error processing benchmarks: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())