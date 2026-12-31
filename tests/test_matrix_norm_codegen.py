from lateralus_lang import Compiler, Target


def test_python_matrix_norm_handles_large_and_small_entries():
    runtime = {}
    result = Compiler().compile_source("let sample = 1", target=Target.PYTHON)
    assert result.ok
    exec(result.python_src, runtime)
    matrix = runtime["Matrix"]
    norm = runtime["mat_norm"]
    for value in (1e200, -1e200, 1e-200, -1e-200):
        assert norm(matrix([[value]])) == abs(value)
    assert norm(matrix([[3.0, 4.0]])) == 5.0
    assert norm(matrix([])) == 0.0
