from lateralus_lang.math_engine import Vector


def test_cross_preserves_orientation_when_products_round_to_same_float():
    n = 2 ** 27
    a = Vector([float(n + 1), float(n), 0.0])
    b = Vector([float(n), float(n - 1), 0.0])
    assert a.cross(b)[2] == -1.0
    assert b.cross(a)[2] == 1.0
    assert a.cross(a)[2] == 0.0
