from pathlib import Path


def _mul_bounds(left, right):
    products = (
        left[0] * right[0],
        left[0] * right[1],
        left[1] * right[0],
        left[1] * right[1],
    )
    return min(products), max(products)


def test_mixed_sign_interval_multiplication_uses_all_corners():
    assert _mul_bounds((-1, 1), (-1, 1)) == (-1, 1)
    assert _mul_bounds((1, 2), (3, 4)) == (3, 8)


def test_ltl_interval_mul_mentions_all_four_endpoint_products():
    source = (Path(__file__).parents[1] / "stdlib" / "interval.ltl").read_text(encoding="utf-8")
    body = source[source.index("fn mul"):source.index("fn contains")]
    for name in ("p1", "p2", "p3", "p4"):
        assert f"let {name} =" in body
    assert "min(min(p1, p2), min(p3, p4))" in body
    assert "max(max(p1, p2), max(p3, p4))" in body
