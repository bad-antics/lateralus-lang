from lateralus_lang import Compiler, Target


def test_ewma_keeps_constant_subnormal_samples():
    runtime = {}
    result = Compiler().compile_source("let sample = 1", target=Target.PYTHON)
    assert result.ok
    exec(result.python_src, runtime)
    ewma = runtime["ewma"]
    for value in (5e-324, -5e-324, 1e308):
        assert ewma([value, value, value], 0.5) == [value] * 3
    assert ewma([2.0, 4.0, 8.0], 0.5) == [2.0, 3.0, 5.5]
