from lateralus_lang.math_engine import linear_regression

def test_linear_regression_avoids_intermediate_intercept_overflow():
    scale = 2.0 ** 1021
    assert linear_regression([4.0, 5.0], [2 * scale, 4 * scale]) == (2 * scale, -6 * scale)
