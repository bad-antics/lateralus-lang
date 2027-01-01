"""Water-meter reconciliation example.

Whole-litre readings from a fixed-width counter (wrap at ``modulus``) are
compared against a per-interval allowance.  A reading flagged as a
replacement starts a fresh baseline: the interval ending at it consumes
nothing, so a new meter is never mistaken for a consumption spike.
"""

MODULUS = 10000
ALLOWANCE = 6


def check_reading(reading, modulus):
    """Return ``reading`` unchanged, or raise ValueError when invalid."""
    if isinstance(reading, bool) or not isinstance(reading, int):
        raise ValueError(("reading must be an integer", reading))
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus <= 0:
        raise ValueError(("modulus must be a positive integer", modulus))
    if reading < 0 or reading >= modulus:
        raise ValueError(("reading out of range", reading, modulus))
    return reading


def usage(prev, cur, modulus, replaced=False):
    """Litres between two consecutive readings.

    ``replaced=True`` marks ``cur`` as the first reading of a fresh meter
    (baseline reset), so the interval consumes nothing.  Otherwise a
    decrease is a single wrap of the fixed-width counter and adds modulus.
    """
    check_reading(prev, modulus)
    check_reading(cur, modulus)
    if replaced:
        return 0
    delta = cur - prev
    if delta < 0:
        delta += modulus
    return delta


def excess(litres, allowance):
    """Litres above the allowance; zero when the interval is within budget."""
    if allowance < 0:
        raise ValueError(("allowance must be non-negative", allowance))
    over = litres - allowance
    return over if over > 0 else 0


def reconcile(readings, modulus=MODULUS, allowance=ALLOWANCE, replacements=()):
    """Reconcile a sequence of readings.

    Returns ``(intervals, consumed_litres, excess_litres)``.
    ``replacements`` holds the indices of readings that start a fresh
    baseline (index 0 cannot be a replacement because it is the baseline
    itself).
    """
    readings = list(readings)
    if len(readings) < 2:
        return (0, 0, 0)
    resets = set(replacements)
    for idx in resets:
        if isinstance(idx, bool) or not isinstance(idx, int) or idx < 1 or idx >= len(readings):
            raise ValueError(("replacement index out of range", idx))
    intervals = consumed = over = 0
    for i in range(1, len(readings)):
        u = usage(readings[i - 1], readings[i], modulus, replaced=(i in resets))
        intervals += 1
        consumed += u
        over += excess(u, allowance)
    return intervals, consumed, over


def checks():
    """Fixed fixtures, including the worked example from the bounty issue."""
    # Issue example: modulus 10_000, readings 9998 -> 3 -> 11 give 13 litres
    # over two intervals.  At 6 litres per interval the excess is 2 (0 + 2),
    # not 1: each interval is clamped to zero excess separately.
    assert usage(9998, 3, 10000) == 5
    assert usage(3, 11, 10000) == 8
    assert reconcile([9998, 3, 11], 10000, 6) == (2, 13, 2)

    # Allowance boundary: exactly at the allowance is not an excess.
    assert excess(6, 6) == 0
    assert excess(7, 6) == 1
    assert excess(0, 6) == 0

    # Wrap boundary: the largest counter value wraps to zero by one litre.
    assert usage(9999, 0, 10000) == 1
    assert usage(0, 9999, 10000) == 9999
    assert usage(500, 500, 10000) == 0

    # Meter replacement starts a fresh baseline: it is not a spike.
    readings = [100, 105, 0, 1]
    without_reset = reconcile(readings, 10000, 6)
    with_reset = reconcile(readings, 10000, 6, replacements=(2,))
    assert without_reset == (3, 9901, 9889)          # 0 read as a wrap spike
    assert with_reset == (3, 6, 0)                   # 5 + 0 + 1 litres, no excess
    assert usage(100, 0, 10000, replaced=True) == 0

    # Invalid readings are rejected, not silently treated as wraps.
    for bad in (-1, 10000, 3.5, True, "7", None):
        try:
            usage(0, bad, 10000)
        except ValueError:
            pass
        else:
            raise AssertionError(("invalid reading accepted", bad))
    try:
        usage(0, 5, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("zero modulus accepted")
    try:
        reconcile([1, 2, 3], 10000, 6, replacements=(0,))
    except ValueError:
        pass
    else:
        raise AssertionError("replacement at index 0 accepted")

    # Degenerate inputs.
    assert reconcile([], 10000, 6) == (0, 0, 0)
    assert reconcile([42], 10000, 6) == (0, 0, 0)


def report():
    """Deterministic sweep; identical loop structure to ``port.ltl``.

    Sweeps a, b, c over 0, 1000, ..., 9000 with modulus 10_000 and
    allowance 6.  ``normal`` treats every interval as a counter reading;
    ``reset`` marks b as a fresh baseline, so a -> b consumes nothing and
    b -> c counts normally.
    """
    modulus = MODULUS
    allowance = ALLOWANCE
    total_intervals = total_consumed = total_over = 0
    reset_intervals = reset_consumed = reset_over = 0
    a = 0
    while a < modulus:
        b = 0
        while b < modulus:
            c = 0
            while c < modulus:
                u1 = usage(a, b, modulus)
                u2 = usage(b, c, modulus)
                total_intervals += 2
                total_consumed += u1 + u2
                total_over += excess(u1, allowance) + excess(u2, allowance)
                u3 = usage(b, c, modulus, replaced=False)
                reset_intervals += 2
                reset_consumed += u3
                reset_over += excess(u3, allowance)
                c += 1000
            b += 1000
        a += 1000
    return (total_intervals, total_consumed, total_over,
            reset_intervals, reset_consumed, reset_over)


def main():
    checks()
    for value in report():
        print(value)


if __name__ == "__main__":
    main()
