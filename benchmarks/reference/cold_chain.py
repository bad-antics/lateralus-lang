"""Cold-chain temperature excursion summary.

Each interval is [start_ts, last_ts, sampled_minutes, peak_excursion, ongoing].
The safe range is inclusive. A breach ends at an in-range reading, or when the
next reading is not exactly `step` minutes later (a sensor gap). `ongoing` is 1
only when the log ends during a breach. Readings must be ordered by timestamp.
"""


def summarize_excursions(readings, low, high, step=1):
    intervals = []
    current = None
    for ts, temp in readings:
        if temp < low:
            deviation = low - temp
        elif temp > high:
            deviation = temp - high
        else:
            if current is not None:
                current[4] = 0
                intervals.append(current)
                current = None
            continue
        if current is not None and ts - current[1] == step:
            current[1] = ts
            current[2] += step
            if deviation > current[3]:
                current[3] = deviation
        else:
            if current is not None:
                current[4] = 0
                intervals.append(current)
            current = [ts, ts, step, deviation, 1]
    if current is not None:
        intervals.append(current)
    return intervals


def benchmark_readings(count):
    readings = [None] * count
    for i in range(count):
        block = i // 4096
        state = (block * 1103515245 + 12345) & 0x7FFFFFFF
        readings[i] = (i + i // 257, -1 + state % 13)
    return readings


DIGEST_MOD = 1000000007


def digest(intervals):
    """Order-sensitive checksum shared with examples/generated/cold_chain.ltl."""
    h = 0
    for interval in intervals:
        for value in interval:
            h = (h * 131 + value) % DIGEST_MOD
    return h


if __name__ == "__main__":
    intervals = summarize_excursions(benchmark_readings(1_000_000), 2, 8, 1)
    print(digest(intervals))
