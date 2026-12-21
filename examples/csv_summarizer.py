#!/usr/bin/env python3
"""CSV Summarizer - Python Port for Lateralus Language Ecosystem.

A robust command-line utility to inspect, analyze, and summarize CSV files,
mirroring the functionality of the Lateralus native CSV summarizer utility.
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union


def infer_type(values: List[str]) -> str:
    """Infer the data type of a column from a list of string values, ignoring empty strings."""
    non_empty = [v.strip() for v in values if v is not None and v.strip() != ""]
    if not non_empty:
        return "empty"

    # Check for boolean
    bool_vals = {"true", "false", "yes", "no", "1", "0"}
    if all(v.lower() in bool_vals for v in non_empty):
        return "bool"

    # Check for integer
    int_count = 0
    float_count = 0
    for v in non_empty:
        try:
            int(v)
            int_count += 1
            continue
        except ValueError:
            pass

        try:
            float(v)
            float_count += 1
            continue
        except ValueError:
            pass

    if int_count == len(non_empty):
        return "int"
    if (int_count + float_count) == len(non_empty):
        return "float"

    return "str"


def parse_numeric(value: str) -> Union[int, float, None]:
    """Parse a string value into an int or float, returning None on failure."""
    if value is None or value.strip() == "":
        return None
    try:
        if "." in value or "e" in value.lower():
            return float(value)
        return int(value)
    except ValueError:
        return None


def summarize_column(name: str, values: List[str]) -> Dict[str, Any]:
    """Compute summary statistics for a single column of string values."""
    total_count = len(values)
    missing_count = sum(1 for v in values if v is None or v.strip() == "")
    valid_values = [v for v in values if v is not None and v.strip() != ""]
    distinct_count = len(set(valid_values))

    col_type = infer_type(values)

    summary: Dict[str, Any] = {
        "name": name,
        "type": col_type,
        "total_count": total_count,
        "missing_count": missing_count,
        "distinct_count": distinct_count,
    }

    if col_type in ("int", "float"):
        numeric_vals = [parse_numeric(v) for v in valid_values]
        numeric_vals = [v for v in numeric_vals if v is not None]

        if numeric_vals:
            min_val = min(numeric_vals)
            max_val = max(numeric_vals)
            mean_val = sum(numeric_vals) / len(numeric_vals)

            # Variance & Std Dev (sample variance)
            if len(numeric_vals) > 1:
                variance = sum((x - mean_val) ** 2 for x in numeric_vals) / (len(numeric_vals) - 1)
                std_dev = math.sqrt(variance)
            else:
                std_dev = 0.0

            summary.update({
                "min": min_val,
                "max": max_val,
                "mean": round(mean_val, 4),
                "std_dev": round(std_dev, 4),
            })
    elif col_type == "str" and valid_values:
        lengths = [len(v) for v in valid_values]
        summary.update({
            "min_length": min(lengths),
            "max_length": max(lengths),
            "avg_length": round(sum(lengths) / len(lengths), 2),
        })

    return summary


def summarize_csv(file_path: Union[str, Path], delimiter: str = ",") -> Dict[str, Any]:
    """Read and summarize a CSV file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, delimiter=delimiter)
        try:
            header = next(reader)
        except StopIteration:
            return {"file": str(path), "row_count": 0, "column_count": 0, "columns": []}

        # Normalize header columns if empty names exist
        columns = [h.strip() if h and h.strip() else f"col_{i}" for i, h in enumerate(header)]
        
        rows: List[List[str]] = []
        for row in reader:
            # Pad or truncate row to match header length
            if len(row) < len(columns):
                row.extend([""] * (len(columns) - len(row)))
            elif len(row) > len(columns):
                row = row[:len(columns)]
            rows.append(row)

    row_count = len(rows)
    column_data: List[List[str]] = [[] for _ in columns]
    for row in rows:
        for i, val in enumerate(row):
            column_data[i].append(val)

    column_summaries = [
        summarize_column(columns[i], column_data[i])
        for i in range(len(columns))
    ]

    return {
        "file": str(path),
        "row_count": row_count,
        "column_count": len(columns),
        "columns": column_summaries,
    }


def print_text_report(summary: Dict[str, Any]) -> None:
    """Print a human-readable summary report to stdout."""
    print("=" * 60)
    print(f" CSV SUMMARY REPORT: {summary['file']}")
    print("=" * 60)
    print(f" Total Rows:    {summary['row_count']:,}")
    print(f" Total Columns: {summary['column_count']:,}")
    print("-" * 60)

    for col in summary["columns"]:
        print(f" Column: {col['name']} [{col['type']}]")
        print(f"   - Missing:  {col['missing_count']:,} ({col['missing_count'] / max(1, summary['row_count']):.1%})")
        print(f"   - Distinct: {col['distinct_count']:,}")

        if "min" in col:
            print(f"   - Min:      {col['min']}")
            print(f"   - Max:      {col['max']}")
            print(f"   - Mean:     {col['mean']}")
            print(f"   - Std Dev:  {col['std_dev']}")
        elif "min_length" in col:
            print(f"   - Min Len:  {col['min_length']}")
            print(f"   - Max Len:  {col['max_length']}")
            print(f"   - Avg Len:  {col['avg_length']}")
        print("-" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Python port of the Lateralus CSV summarizer utility."
    )
    parser.add_argument("file", type=str, help="Path to the CSV file to summarize")
    parser.add_argument(
        "-d", "--delimiter", type=str, default=",", help="CSV field delimiter (default: ',')"
    )
    parser.add_argument(
        "--json", action="store_true", help="Output summary in JSON format"
    )

    args = parser.parse_args()

    try:
        summary = summarize_csv(args.file, delimiter=args.delimiter)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print_text_report(summary)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()