#!/usr/bin/env python3
"""Finite-buffer queue replay: Python reference and trace runner.

Per-tick order is fixed: admit arrivals into the finite queue first, then serve
up to ``service`` items from the front. ``waiting`` counts item-ticks left in
the queue at the end of each tick.

The aggregate simulator (``simulate``) and the independent timestamped FIFO
checker (``timestamp_fifo``) intentionally use different state and loops.
"""
from __future__ import annotations

import argparse
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

SAMPLE_BATCHES = (4, 5, 0, 1)
SAMPLE_CAPACITY = 5
SAMPLE_SERVICE = 2

CASE_CAPACITIES = (0, 1, 2, 3, 5, 8)
CASE_SERVICES = (0, 1, 2, 3, 5, 8)
CASE_BATCHES = (4, 5, 0, 1, 0, 3, 7, 2)

TRACE_TICKS = 1_000_000
TRACE_CAPACITY = 5
TRACE_SERVICE = 2
HASH_MOD = 2_147_483_647


@dataclass(frozen=True)
class Stats:
    served: int
    dropped: int
    waiting: int
    residual: int


@dataclass(frozen=True)
class TraceStats:
    bytes_read: int
    input_hash: int
    served: int
    dropped: int
    waiting: int
    residual: int


def _validate(capacity: int, service: int) -> None:
    if capacity < 0:
        raise ValueError("capacity must be non-negative")
    if service < 0:
        raise ValueError("service must be non-negative")


def simulate(batches: Iterable[int], capacity: int, service: int) -> Stats:
    """Aggregate simulator: one queue-length counter, admit then serve."""
    _validate(capacity, service)
    qlen = 0
    served = 0
    dropped = 0
    waiting = 0
    for arrivals in batches:
        if arrivals < 0:
            raise ValueError("arrivals must be non-negative")
        room = capacity - qlen
        admitted = arrivals if arrivals < room else room
        dropped += arrivals - admitted
        qlen += admitted

        take = service if service < qlen else qlen
        served += take
        qlen -= take
        waiting += qlen
    return Stats(served=served, dropped=dropped, waiting=waiting, residual=qlen)


def timestamp_fifo(batches: Iterable[int], capacity: int, service: int) -> Stats:
    """Independent checker: FIFO of per-item arrival ticks, no aggregate reuse."""
    _validate(capacity, service)
    arrivals_at: deque[int] = deque()
    served = 0
    dropped = 0
    waiting = 0
    tick = -1
    for tick, arrivals in enumerate(batches):
        if arrivals < 0:
            raise ValueError("arrivals must be non-negative")
        for _ in range(arrivals):
            if len(arrivals_at) < capacity:
                arrivals_at.append(tick)
            else:
                dropped += 1

        for _ in range(service):
            if not arrivals_at:
                break
            arrived = arrivals_at.popleft()
            served += 1
            waiting += tick - arrived

    # Items still queued at the end waited through every tick end from arrival
    # to the final tick inclusive: (tick + 1) - arrived.
    for arrived in arrivals_at:
        waiting += (tick + 1) - arrived
    return Stats(served=served, dropped=dropped, waiting=waiting, residual=len(arrivals_at))


def run_trace(data: bytes, capacity: int = TRACE_CAPACITY, service: int = TRACE_SERVICE) -> TraceStats:
    """Consume raw batch bytes, updating queue stats and input hash in one pass."""
    _validate(capacity, service)
    qlen = 0
    served = 0
    dropped = 0
    waiting = 0
    input_hash = 0
    for arrivals in data:
        input_hash = (input_hash * 131 + arrivals) % HASH_MOD
        room = capacity - qlen
        admitted = arrivals if arrivals < room else room
        dropped += arrivals - admitted
        qlen += admitted
        take = service if service < qlen else qlen
        served += take
        qlen -= take
        waiting += qlen
    return TraceStats(
        bytes_read=len(data),
        input_hash=input_hash,
        served=served,
        dropped=dropped,
        waiting=waiting,
        residual=qlen,
    )


def _parity(primary: Stats, independent: Stats) -> str:
    if (
        primary.served == independent.served
        and primary.dropped == independent.dropped
        and primary.waiting == independent.waiting
    ):
        return "ok"
    return "FAIL"


def _sample_line() -> tuple[str, bool]:
    primary = simulate(SAMPLE_BATCHES, SAMPLE_CAPACITY, SAMPLE_SERVICE)
    independent = timestamp_fifo(SAMPLE_BATCHES, SAMPLE_CAPACITY, SAMPLE_SERVICE)
    parity = _parity(primary, independent)
    line = (
        f"sample cap={SAMPLE_CAPACITY} service={SAMPLE_SERVICE} "
        f"served={primary.served} dropped={primary.dropped} waiting={primary.waiting} "
        f"fifo_served={independent.served} fifo_dropped={independent.dropped} "
        f"fifo_waiting={independent.waiting} parity={parity}"
    )
    ok = parity == "ok" and (
        primary.served == 8 and primary.dropped == 2 and primary.waiting == 6
    )
    return line, ok


def iter_cases() -> list[tuple[int, int, int]]:
    cases: list[tuple[int, int, int]] = []
    index = 0
    for capacity in CASE_CAPACITIES:
        for service in CASE_SERVICES:
            index += 1
            cases.append((index, capacity, service))
    return cases


def _case_lines() -> tuple[list[str], int]:
    lines: list[str] = []
    matched = 0
    for index, capacity, service in iter_cases():
        primary = simulate(CASE_BATCHES, capacity, service)
        independent = timestamp_fifo(CASE_BATCHES, capacity, service)
        parity = _parity(primary, independent)
        if parity == "ok":
            matched += 1
        lines.append(
            f"case index={index} cap={capacity} service={service} "
            f"served={primary.served} dropped={primary.dropped} waiting={primary.waiting} "
            f"fifo_served={independent.served} fifo_dropped={independent.dropped} "
            f"fifo_waiting={independent.waiting} parity={parity}"
        )
    return lines, matched


def _trace_line(data: bytes) -> tuple[str, bool]:
    n = len(data)
    if n == 0:
        return "trace bytes=0 skipped=1", True
    if n != TRACE_TICKS:
        return f"trace bytes={n} error=input_size", False
    result = run_trace(data)
    line = (
        f"trace bytes={result.bytes_read} input_hash={result.input_hash} "
        f"served={result.served} dropped={result.dropped} waiting={result.waiting} "
        f"residual={result.residual}"
    )
    return line, True


def build_output(trace_data: bytes = b"") -> tuple[list[str], bool]:
    lines: list[str] = []
    sample, sample_ok = _sample_line()
    lines.append(sample)
    cases, matched = _case_lines()
    lines.extend(cases)
    lines.append(f"summary cases={len(cases)} matched={matched}")
    trace, trace_ok = _trace_line(trace_data)
    lines.append(trace)
    return lines, sample_ok and matched == len(cases) and trace_ok


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trace",
        default=None,
        help="pinned raw trace file; '-' reads stdin; omitted means zero bytes",
    )
    args = parser.parse_args(argv)

    if args.trace is None:
        data = b""
    elif args.trace == "-":
        data = sys.stdin.buffer.read()
    else:
        data = Path(args.trace).read_bytes()

    lines, ok = build_output(data)
    sys.stdout.write("\n".join(lines) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
