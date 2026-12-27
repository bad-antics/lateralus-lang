#!/usr/bin/env python3
"""Two checkout lanes, one FIFO line — Python reference (lateralus-lang#3151).

The queue is the arrival stream in the order given: every arrival is a pair
(arrival_minute, service_minutes).  Each arrival joins the lane that becomes
free first (ties -> lower lane index), starts at max(arrival, lane_free) and
occupies that lane for service_minutes.

simulate(arrivals) returns (waits, total_wait, longest_wait, closing_time).
"""


def simulate(arrivals):
    free = [0, 0]
    waits = []
    for t, s in arrivals:
        lane = 0 if free[0] <= free[1] else 1
        start = max(t, free[lane])
        waits.append(start - t)
        free[lane] = start + s
    total = sum(waits)
    longest = max(waits) if waits else 0
    closing = max(free) if arrivals else 0
    return waits, total, longest, closing


if __name__ == "__main__":
    for case in (
        [(0, 6), (1, 3), (2, 4), (6, 1), (6, 3), (12, 1)],
        [(0, 10), (0, 10), (1, 1)],
        [],
    ):
        waits, total, longest, closing = simulate(case)
        print(f"arrivals={case} waits={waits} total={total} "
              f"longest={longest} closing={closing}")
