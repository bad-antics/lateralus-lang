"""Check the bitwise index conversions against a geometric construction."""

from benchmarks.reference.hilbert import checksum, hilbert_index, raster_offset


def quadrant_curve(side):
    if side == 1:
        return [(0, 0)]
    half = side // 2
    quadrant = quadrant_curve(half)
    return (
        [(y, x) for x, y in quadrant]
        + [(x, y + half) for x, y in quadrant]
        + [(x + half, y + half) for x, y in quadrant]
        + [(side - 1 - y, half - 1 - x) for x, y in quadrant]
    )


def test_both_directions_against_quadrant_order():
    for side in (1, 2, 4, 8, 16, 32):
        for index, (x, y) in enumerate(quadrant_curve(side)):
            offset = side * y + x
            assert raster_offset(side, index) == offset
            assert hilbert_index(side, offset) == index


def test_benchmark_checksum():
    side = 512
    expected = 0
    for x, y in quadrant_curve(side):
        expected = (31 * expected + y * side + x) % 1_000_003
    assert expected == 43_210
    assert checksum(side) == expected
