"""Summarize namespace resource-quota drift from a snapshot.

The input is a list of rows with namespace, hard_cpu, used_cpu, hard_memory,
and used_memory.  The output is deterministic and intentionally small so it
can be compared byte-for-byte with the Lateralus port.
"""
from __future__ import annotations


def summarize(rows: list[dict[str, float | str]]) -> list[str]:
    totals: dict[str, dict[str, float]] = {}
    for row in rows:
        ns = str(row["namespace"])
        bucket = totals.setdefault(ns, {"hard_cpu": 0.0, "used_cpu": 0.0,
                                       "hard_memory": 0.0, "used_memory": 0.0})
        for key in bucket:
            value = row.get(key)
            if value is None:
                continue
            bucket[key] += float(value)
    out: list[str] = []
    for ns in sorted(totals):
        v = totals[ns]
        cpu = 0.0 if v["hard_cpu"] == 0 else v["used_cpu"] / v["hard_cpu"] * 100
        mem = 0.0 if v["hard_memory"] == 0 else v["used_memory"] / v["hard_memory"] * 100
        peak = max(cpu, mem)
        status = "over" if peak > 100 else "near" if peak >= 80 else "ok"
        out.append(f"{ns}|cpu={cpu:.1f}%|memory={mem:.1f}%|{status}")
    return out


if __name__ == "__main__":
    sample = [
        {"namespace": "batch", "hard_cpu": 8, "used_cpu": 4, "hard_memory": 16, "used_memory": 15},
        {"namespace": "batch", "hard_cpu": 0, "used_cpu": 2, "hard_memory": 0, "used_memory": 1},
        {"namespace": "web", "hard_cpu": 4, "used_cpu": 5, "hard_memory": 10, "used_memory": 7},
    ]
    print("\n".join(summarize(sample)))

