"""
Lateralus Benchmark Ingestion Pipeline (benchmark-ingest)
Author: Engineering Core / Performance Guild
"""

import json
import csv
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

@dataclass
case_record:
    name: str
    iterations: int
    time_ns_mean: float
    time_ns_std: float = 0.0
    memory_bytes: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

@class
class BenchmarkReport:
    version: str
    timestamp: str
    target: str
    cases: List[CaseRecord] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "timestamp": self.timestamp,
            "target": self.target,
            "cases": [
                {
                    "name": c.name,
                    "iterations": c.iterations,
                    "time_ns_mean": c.time_ns_mean,
                    "time_ns_std": c.time_ns_std,
                    "memory_bytes": c.memory_bytes,
                    "extra": c.extra,
                }
                for c in self.cases
            ],
        }

def ingest_json_benchmark(file_path: Path) -> BenchmarkReport:
    """Ingests benchmark results from a JSON formatted performance report."""
    if not file_path.exists():
        raise FileNotFoundError(f"Benchmark file not found: {file_path}")
    
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    cases = []
    for raw in data.get("cases", []):
        cases.append(
            CaseRecord(
                name=raw["name"],
                iterations=int(raw.get("iterations", 1)),
                time_ns_mean=float(raw["time_ns_mean"]),
                time_ns_std=float(raw.get("time_ns_std", 0.0)),
                memory_bytes=int(raw.get("memory_bytes", 0)),
                extra=raw.get("extra", {}),
            )
        )

    return BenchmarkReport(
        version=str(data.get("version", "1.0")),
        timestamp=str(data.get("timestamp", "")),
        target=str(data.get("target", "unknown")),
        cases=cases,
    )

def ingest_csv_benchmark(file_path: Path, target_