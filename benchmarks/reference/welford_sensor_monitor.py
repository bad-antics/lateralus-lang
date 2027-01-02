"""Streaming mean and sample variance for deterministic sensor inputs."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

SCALE = 1_000_000
BENCHMARK_COUNT = 600_000


@dataclass
class RunningStatistics:
    """Track only the observation count, mean, and squared deviations."""

    count: int = 0
    mean: float = 0.0
    m2: float = 0.0

    def add(self, value: float) -> None:
        self.count += 1
        delta = value - self.mean
        self.mean += delta / self.count
        self.m2 += delta * (value - self.mean)

    def variance(self) -> float:
        """Return sample variance, or 0.0 if fewer than two readings exist."""
        if self.count < 2:
            return 0.0
        return self.m2 / (self.count - 1)


def summarize(readings: Iterable[int]) -> RunningStatistics:
    """Summarize readings without materializing the stream."""
    result = RunningStatistics()
    for reading in readings:
        result.add(float(reading))
    return result


def synthetic_signal(count: int) -> Iterator[int]:
    """Produce the same bounded input as the Lateralus example."""
    for index in range(count):
        yield (index * 73 + 19) % 4093 - 2046


def print_summary(stats: RunningStatistics) -> None:
    print(stats.count)
    print(int(stats.mean * SCALE))
    print(int(stats.variance() * SCALE))


def main() -> None:
    print_summary(summarize(()))
    print_summary(summarize((7,)))
    print_summary(summarize((7, 7, 7, 7)))
    print_summary(summarize(range(1, 4)))
    print_summary(summarize(synthetic_signal(BENCHMARK_COUNT)))


if __name__ == "__main__":
    main()
