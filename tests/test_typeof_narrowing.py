from lateralus_lang.ast_nodes import BinOp, CallExpr, Ident, Literal
from lateralus_lang.type_system import ANY, INT, OptionalType, TypeEnvironment, TypeNarrower


def test_type_of_guard_narrows_only_the_true_scope():
    env = TypeEnvironment()
    env.define("x", ANY)
    call = CallExpr(callee=Ident(name="type_of"), args=[Ident(name="x")])
    guard = BinOp(op="==", left=call, right=Literal(value="int", kind="str"))
    yes, no = TypeNarrower.narrow_from_condition(env, guard)
    assert yes.lookup("x") == INT
    assert no.lookup("x") == env.lookup("x") == ANY


def test_nil_equality_still_narrows_the_false_scope():
    env = TypeEnvironment()
    env.define("x", OptionalType(INT))
    guard = BinOp(op="==", left=Ident(name="x"), right=Literal(value=None, kind="nil"))
    yes, no = TypeNarrower.narrow_from_condition(env, guard)
    assert yes.lookup("x") == OptionalType(INT)
    assert no.lookup("x") == INT
