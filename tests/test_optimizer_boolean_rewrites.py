"""
tests/test_optimizer_boolean_rewrites.py — regression for issue #3142.

`Optimizer.optimize_constant` folds `and`/`or` using operand-returning
semantics (like Python), while `Optimizer.optimize_algebraic` used to apply
the Boolean identities to non-Boolean left operands. For example
`"ok" or True` folded to `"ok"` but was rewritten to `True`. Any algebraic
rewrite must preserve the folded value and its type, or decline.
"""
from itertools import product

from lateralus_lang.optimizer import OptLevel, Optimizer


def test_algebraic_rewrites_agree_with_constant_folding():
    opt = Optimizer(OptLevel.O2)
    mismatches = []
    checked = 0
    for op, left, right in product(
        ("and", "or"), (False, True, 0, 1, "", "ok"), (False, True)
    ):
        folded, expected = opt.optimize_constant(op, left, right)
        assert folded
        rewrite = opt.optimize_algebraic(op, left, right)
        if rewrite is None:
            continue
        checked += 1
        kind, actual = rewrite
        assert kind in ("identity", "const")
        if type(actual) is not type(expected) or actual != expected:
            mismatches.append((left, op, right, expected, rewrite))
    assert mismatches == []
    # All 8 true Boolean pairs are still simplified.
    assert checked == 8


def test_non_boolean_left_operands_are_not_rewritten():
    opt = Optimizer(OptLevel.O2)
    assert opt.optimize_algebraic("and", "ok", True) is None
    assert opt.optimize_algebraic("or", "ok", True) is None
    assert opt.optimize_algebraic("and", 0, False) is None
    assert opt.optimize_algebraic("or", 1, False) is None
