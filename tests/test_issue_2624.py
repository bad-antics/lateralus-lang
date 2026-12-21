from lateralus_lang.math_engine import derivative

def test_product_rule_can_cancel_overflowing_terms():
    scale = 2.0 ** 1023

    def quadratic(x):
        return (2.0 + scale * x) * (3.0 - scale * x)

    assert derivative(quadratic, 0.0) == scale
