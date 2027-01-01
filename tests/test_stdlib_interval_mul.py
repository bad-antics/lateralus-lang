"""
tests/test_stdlib_interval_mul.py ─  stdlib.interval mul regression (#2943)
Interval multiplication must take the min and max over all four corner
products. The old code took the min of only the diagonal products and the
max of only the cross products, which reverses the bounds (e.g.
[-1,1] x [-1,1] gave [1,-1]) and can drop valid products (e.g. [1,2]x[3,4]
gave [3,6], excluding 2*4).

The real stdlib/interval.ltl does not compile standalone (a pre-existing
LexError in `add`; the #2943 reporter noted "source review only"), so this
test extracts the shipped `mul` arithmetic (the `let` lines that compute
`lower`/`upper`) from the stdlib source, rewrites the struct field accesses
to plain locals, and runs it through the Lateralus compiler to confirm the
shipped arithmetic is the four-products min/max.
"""
import math
import re
from pathlib import Path

from lateralus_lang.compiler import Compiler, Target

INTERVAL = Path(__file__).parent.parent / "stdlib" / "interval.ltl"


def _mul_arithmetic() -> str:
    """Return only the `let` lines that compute `lower`/`upper` in mul(),
    with struct field accesses rewritten to plain locals."""
    src = INTERVAL.read_text(encoding="utf-8")
    m = re.search(r"fn mul\(left: Interval, right: Interval\)\s*->\s*Interval\s*\{(.*?)\n    \}",
                  src, re.DOTALL)
    assert m, "mul not found in stdlib/interval.ltl"
    body = m.group(1)
    body = (body
            .replace("left.lower", "l1").replace("left.upper", "u1")
            .replace("right.lower", "l2").replace("right.upper", "u2"))
    # Keep only the `let` arithmetic lines (drop the if/else/new block, which
    # uses the `float('-inf')` idiom that does not lex in a standalone fn).
    lines = [ln for ln in body.split("\n") if ln.strip().startswith("let")]
    assert lines, "no let lines found in mul()"
    return "\n".join(lines)


def _mul(l1: float, u1: float, l2: float, u2: float):
    src = ("fn f(l1: float, u1: float, l2: float, u2: float) {\n"
           + _mul_arithmetic()
           + "\n    return [lower, upper]\n}\n")
    result = Compiler().compile_source(src, filename="interval_probe.ltl", target=Target.PYTHON)
    assert result.ok, result.errors
    ns = {"__name__": "interval_probe", "math": math}
    exec(result.python_src, ns)
    return tuple(ns["f"](l1, u1, l2, u2))


class TestIntervalMul:
    def test_symmetric_minus_one_to_one(self):
        # #2943 — [-1,1] x [-1,1] must be [-1,1], not [1,-1].
        assert _mul(-1.0, 1.0, -1.0, 1.0) == (-1.0, 1.0)

    def test_positive_intervals_keep_all_products(self):
        # #2943 — [1,2] x [3,4] must be [3,8], not [3,6] (2*4 excluded).
        assert _mul(1.0, 2.0, 3.0, 4.0) == (3.0, 8.0)

    def test_mixed_sign(self):
        # [-2,-1] x [3,4] -> [-8,-3]
        assert _mul(-2.0, -1.0, 3.0, 4.0) == (-8.0, -3.0)

    def test_crossing_zero(self):
        # [-3,-1] x [2,5] -> [-15,-2]
        assert _mul(-3.0, -1.0, 2.0, 5.0) == (-15.0, -2.0)

    def test_point_intervals(self):
        # 2 x 3 == 6
        assert _mul(2.0, 2.0, 3.0, 3.0) == (6.0, 6.0)

    def test_lower_never_exceeds_upper(self):
        # Across a spread of inputs, the result must be a valid interval.
        cases = [(-1, 1, -1, 1), (1, 2, 3, 4), (-2, -1, 3, 4),
                 (-3, -1, 2, 5), (0, 5, -2, 2), (-4, 4, -4, 4)]
        for l1, u1, l2, u2 in cases:
            lo, hi = _mul(float(l1), float(u1), float(l2), float(u2))
            assert lo <= hi, (l1, u1, l2, u2, lo, hi)
