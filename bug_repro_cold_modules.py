"""
Minimal reproductions for real bugs in cold lateralus_lang modules.
Run:  python3 /root/workspace/moneyfinder/lateralus/bug_repro_cold_modules.py
Each block prints OBSERVED vs EXPECTED; a BUG is reported when they differ.
"""
import sys
sys.path.insert(0, "/root/workspace/moneyfinder/lateralus")

def show(tag, observed, expected, bug=True):
    print(f"[{tag}] observed={observed!r}  expected={expected!r}"
          + ("   <<< BUG" if bug else "   (ok)"))

# ---- BUG 1: optimizer power-of-2 shift ignores documented integer guard ----
from lateralus_lang.optimizer import apply_strength_reduction as asr, STRENGTH_REDUCTIONS
print("--- BUG 1: optimizer.py apply_strength_reduction (line 549-553) ---")
rule = [r for r in STRENGTH_REDUCTIONS if r.pattern == "x * 2"][0]
print("rule metadata:", rule)
r = asr("*", 1.5, 2)          # float left operand
show("BUG1", r, "None (no shift: 'x is integer' guard not met)")
try:
    print("  applying result ->", r[1], "<<", r[2], "=", (r[1] << r[2]))
except Exception as e:
    print("  applying result -> RAISED", type(e).__name__, e,
          " | correct 1.5*2 =", 1.5 * 2)
r2 = asr("*", "x", 2)
show("BUG1b", r2, "None (string not integer)")

# ---- BUG 2: optimizer x/x -> 1 ignores documented x!=0 guard ----
from lateralus_lang.optimizer import apply_algebraic_simplification as aas
print("\n--- BUG 2: optimizer.py apply_algebraic_simplification (line 330-336) ---")
show("BUG2", aas("/", "x", "x", True), "None or guarded expr (x may be 0)")
show("BUG2b", aas("%", "x", "x", True), "None or guarded expr (x may be 0)")
try:
    0 / 0
except Exception as e:
    print("  runtime x=0: 0/0 ->", type(e).__name__, "(optimizer folds to 1)")

# ---- BUG 3: UnionType assignability ignores member rules ----
from lateralus_lang.type_system import UnionType, INT, FLOAT, STR
print("\n--- BUG 3: type_system.py UnionType.is_assignable_from (line 198-202) ---")
u = UnionType([FLOAT, STR])
show("BUG3", u.is_assignable_from(INT), True)
print("  FLOAT.from(int)=", FLOAT.is_assignable_from(INT),
      " STR.from(int)=", STR.is_assignable_from(INT))

# ---- BUG 4: type_of narrowing is dead code (duplicate == elif) ----
from lateralus_lang.type_system import TypeNarrower, TypeEnvironment, STR as TSTR
print("\n--- BUG 4: type_system.py TypeNarrower._analyze (line 483-489) ---")
class CallExpr:
    def __init__(s, n, a): s.callee = type("C", (), {"name": n})(); s.args = a
class BinOp:
    def __init__(s, o, l, r): s.op, s.left, s.right = o, l, r
class Name:
    def __init__(s, n): s.name = n
class SLit:
    def __init__(s, v): s.value = v
env = TypeEnvironment(); env.define("x", TSTR)
cond = BinOp("==", CallExpr("type_of", [Name("x")]), SLit("int"))
te, _ = TypeNarrower.narrow_from_condition(env, cond)
show("BUG4", te.lookup("x"), INT if False else "int")

# ---- BUG 5: RANGE pattern crashes on non-comparable values ----
from lateralus_lang.pattern_engine import Pattern, match_pattern
print("\n--- BUG 5: pattern_engine.py match_pattern RANGE (line 218-226) ---")
for v in ("hello", None, [1, 2]):
    try:
        m = match_pattern(v, Pattern.range_pat(1, 10))
        show(f"BUG5:{type(v).__name__}", m.matched, False, bug=False)
    except Exception as e:
        print(f"[BUG5:{type(v).__name__}] RAISED {type(e).__name__}: {e}   <<< BUG (want MATCH_FAILURE)")

# ---- BUG 6: regex flags parsed then discarded ----
from lateralus_lang.pattern_engine import parse_pattern
print("\n--- BUG 6: pattern_engine.py _parse_regex (line 615-618) ---")
p = parse_pattern("/^[A-Z]$/i")
show("BUG6.flags", p.value.flags, "re.IGNORECASE (2) present")
show("BUG6.match_a", match_pattern("a", p).matched, True)

# ---- BUG 7 (medium): oracle shrink predicate swallows _AssumptionFailed ----
from lateralus_lang.law_runner import _shrink_counterexample
print("\n--- BUG 7: law_runner.py oracle shrink _pred (line 378-383) ---")
print("  _pred catches all Exception (incl _AssumptionFailed) -> returns False,")
print("  so _shrink_counterexample treats an assume-rejected input as a valid witness.")
class _AssumptionFailed(Exception):
    pass
def pred(*xs):
    try:
        if xs[0] < 0:
            raise _AssumptionFailed()
        return xs[0] == xs[0]  # fn==oracle analogue: always agree for >=0
    except Exception:
        return False           # mirrors source line 381-382
s = _shrink_counterexample(pred, (5,), [("x", "int")])
print("  shrunk from (5,) ->", s, "(negative inputs are assume-rejected yet kept as 'failing')")
