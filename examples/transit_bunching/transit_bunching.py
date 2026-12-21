#!/usr/bin/env python3
"""Reconstructed Python reference for the bus bunching analytics example.

This reference reproduces the metrics published in issue #2043 for 100,000
gaps generated with seed 42 and a 600-second scheduled interval:
25,117 short gaps, longest run 7, mean wait 400,535 ms. The original source
was not included in the issue; the definitions below are documented in
examples/transit_bunching/README.md so they can be reconciled by maintainers.

Metric definitions (arrival timestamps in seconds, any input order):
  - arrivals are sorted ascending; duplicate values have gap 0;
  - a gap is short iff gap * 2 < scheduled_interval (strict half-headway);
  - longest_run is the longest consecutive run of short gaps;
  - mean_wait_ms = int(sum(gap^2) / (2 * sum(gap)) * 1000) for positive span,
    else 0.
"""
from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_GAPS = 100_000
DEFAULT_SEED = 42
DEFAULT_INTERVAL_S = 600
DATA_RELATIVE_PATH = "examples/transit_bunching/data/arrivals_seed42.txt"


@dataclass(frozen=True)
class TransitMetrics:
    """Summary metrics for one arrival series."""

    short_gaps: int
    longest_run: int
    mean_wait_ms: int


def generate_arrivals(
    gap_count: int = DEFAULT_GAPS,
    seed: int = DEFAULT_SEED,
    scheduled_interval: int = DEFAULT_INTERVAL_S,
) -> list[int]:
    """Generate cumulative arrival timestamps from seeded integer gaps.

    Each gap is drawn uniformly from [0, 2 * scheduled_interval] inclusive.
    The returned list has gap_count + 1 entries and starts at arrival 0.
    """
    rng = random.Random(seed)
    max_gap = 2 * scheduled_interval
    arrivals: list[int] = [0]
    current = 0
    for _ in range(gap_count):
        current += rng.randint(0, max_gap)
        arrivals.append(current)
    return arrivals


def analyze_arrivals(
    arrivals: Iterable[int],
    scheduled_interval: int = DEFAULT_INTERVAL_S,
) -> TransitMetrics:
    """Compute short-gap count, longest bunched run, and mean wait in ms."""
    ordered = sorted(arrivals)
    short_gaps = 0
    longest_run = 0
    current_run = 0
    sum_gap = 0
    sum_gap_sq = 0
    for i in range(1, len(ordered)):
        gap = ordered[i] - ordered[i - 1]
        if gap * 2 < scheduled_interval:
            short_gaps += 1
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
        else:
            current_run = 0
        sum_gap += gap
        sum_gap_sq += gap * gap
    mean_wait_ms = 0
    if sum_gap > 0:
        mean_wait_ms = int(sum_gap_sq / (2 * sum_gap) * 1000)
    return TransitMetrics(short_gaps, longest_run, mean_wait_ms)


def format_metrics(metrics: TransitMetrics) -> str:
    """Render metrics in the canonical single-line format."""
    return (
        f"short_gaps={metrics.short_gaps} "
        f"longest_run={metrics.longest_run} "
        f"mean_wait_ms={metrics.mean_wait_ms}"
    )


def parse_metrics(line: str) -> TransitMetrics:
    """Parse the canonical single-line format back into TransitMetrics."""
    fields: dict[str, str] = {}
    for part in line.strip().split():
        key, sep, value = part.partition("=")
        if not sep:
            raise ValueError(f"invalid metric field: {part!r}")
        fields[key] = value
    return TransitMetrics(
        short_gaps=int(fields["short_gaps"]),
        longest_run=int(fields["longest_run"]),
        mean_wait_ms=int(fields["mean_wait_ms"]),
    )


def generate_dataset(
    path: str | Path,
    gaps: int = DEFAULT_GAPS,
    seed: int = DEFAULT_SEED,
    interval: int = DEFAULT_INTERVAL_S,
) -> list[int]:
    """Write one arrival timestamp per line and return the generated list."""
    arrivals = generate_arrivals(gaps, seed, interval)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{t}\n" for t in arrivals), encoding="utf-8")
    return arrivals


def read_arrivals(path: str | Path) -> list[int]:
    """Read arrival timestamps from a text file, ignoring blank lines."""
    text = Path(path).read_text(encoding="utf-8")
    return [int(line.strip()) for line in text.splitlines() if line.strip()]


def _write_or_print(args: argparse.Namespace) -> int:
    if args.generate:
        arrivals = generate_dataset(args.generate, args.gaps, args.seed, args.interval)
        metrics = analyze_arrivals(arrivals, args.interval)
    elif args.input:
        metrics = analyze_arrivals(read_arrivals(args.input), args.interval)
    else:
        metrics = analyze_arrivals(
            generate_arrivals(args.gaps, args.seed, args.interval),
            args.interval,
        )
    print(format_metrics(metrics))
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line parser for the reference implementation."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--generate", metavar="PATH", help="generate arrivals file at PATH")
    parser.add_argument("--input", metavar="PATH", help="analyze arrivals file at PATH")
    parser.add_argument("--gaps", type=int, default=DEFAULT_GAPS, help="number of gaps to generate")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="RNG seed for generation")
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL_S,
        help="scheduled headway in seconds",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return _write_or_print(args)


if __name__ == "__main__":
    raise SystemExit(main())
