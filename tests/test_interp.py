import contextlib
import io

import pytest

from lateralus_lang.compiler import Compiler, Target


@pytest.mark.parametrize("sign", ["", "-"])
def test_interp_preserves_small_interior_values(sign):
    source = f"""
println(interp(1e-200, [0.0, 1e200], [0.0, {sign}1e200]))
println(interp(1e-200, [0.0, 1.0, 1e200], [0.0, {sign}1.0, {sign}1e200]))
println(interp(0.0, [0.0, 1e200], [0.0, {sign}1e200]))
"""
    result = Compiler().compile_source(source, target=Target.PYTHON)
    assert result.ok, result.errors
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exec(result.python_src, {})
    direct, split, start = map(float, output.getvalue().splitlines())
    expected = -1e-200 if sign else 1e-200
    assert direct == pytest.approx(expected, rel=1e-14, abs=0.0)
    assert split == pytest.approx(expected, rel=1e-14, abs=0.0)
    assert start == 0.0
