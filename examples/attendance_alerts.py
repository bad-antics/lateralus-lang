"""Rolling attendance alerts with excused sessions.

A rolling window over the last four non-excused lessons drives an
attendance alert: whenever the window's attendance first drops below
75 percent, an alert fires at that lesson. Excused lessons (E) are
skipped entirely - they are neither absences nor counted lessons - so
they never displace a lesson that should have been counted.

    P = present, A = absent, E = excused

Usage:
    python examples/attendance_alerts.py "PPEAPAEPPPAA"
"""

import sys

WINDOW = 4
# Below target when present * 4 < TARGET_NUM * WINDOW, i.e. strictly under 75%.
TARGET_NUM = 3


def attendance_alerts(lessons):
    """Return the 1-based positions of lessons where rolling attendance
    over the last WINDOW non-excused lessons drops below the target.

    A fixed-size queue and integer comparisons keep the scan linear;
    alerts fire on the transition into the below-target state, not on
    every below-target window.
    """
    window = []            # present-bits of the most recent non-excused lessons
    alerts = []
    below = False
    for position, code in enumerate(lessons, start=1):
        if code == 'E':
            continue       # excused: neither an absence nor a counted lesson
        window.append(code == 'P')
        if len(window) > WINDOW:
            del window[0]  # keep the queue fixed-size
        if len(window) < WINDOW:
            continue       # the first full window decides nothing by itself
        now_below = sum(window) * 4 < TARGET_NUM * WINDOW
        if now_below and not below:
            alerts.append(position)
        below = now_below
    return alerts


def main():
    lessons = sys.argv[1] if len(sys.argv) > 1 else 'PPEAPAEPPPAA'
    print('lessons:', ' '.join(lessons))
    alerts = attendance_alerts(lessons)
    print('alerts at original lesson positions:', alerts if alerts else 'none')


if __name__ == '__main__':
    main()
