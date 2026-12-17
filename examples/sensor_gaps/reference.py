"""Report missing one-minute readings from a headerless timestamp,value stream."""

import sys
from collections.abc import Iterable, Iterator

PERIOD = 60


def timestamps(lines: Iterable[bytes]) -> Iterator[int]:
    """Validate unquoted two-column sensor rows and yield epoch seconds."""
    for line in lines:
        row = line.removesuffix(b"\r\n").removesuffix(b"\n")
        stamp, _, value = row.partition(b",")
        if not stamp.isdigit() or len(stamp) > 12:
            raise ValueError("invalid reading")
        if not value or b"," in value or b'"' in value or b"\r" in value:
            raise ValueError("invalid reading")
        yield int(stamp)


def gaps(samples: Iterable[int]) -> Iterator[tuple[int, int]]:
    """Yield the first missing timestamp and the length of each gap."""
    previous = None
    for stamp in samples:
        if previous is not None:
            delta = stamp - previous
            if delta <= 0 or delta % PERIOD:
                raise ValueError("invalid reading")
            if delta > PERIOD:
                yield previous + PERIOD, delta // PERIOD - 1
        previous = stamp


def main() -> int:
    """Stream results without retaining previous rows."""
    try:
        for first, count in gaps(timestamps(sys.stdin.buffer)):
            print(f"{first},{count}")
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
