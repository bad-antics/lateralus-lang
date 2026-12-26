from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import re
from lateralus_lang.compiler import Compiler, Target

source = Path("stdlib/grugbot/scanner.ltl").read_text(encoding="utf-8")
tiers = re.findall(r"^pub const TIER_.*", source, re.M)
selector = re.search(r"^pub fn screen_input_complexity\(.*?^}", source, re.M | re.S)
if len(tiers) != 3 or not selector:
    raise RuntimeError("The scanner source has changed. Check the example revision.")

cases = [(9, 0), (10, 0), (29, 0), (30, 0), (10, 2), (0, 3)]
calls = [f"    println(screen_input_complexity({[0] * n}, {t}))" for n, t in cases]
program = "\n".join([*tiers, selector[0], "fn main() {", *calls, "}"])
result = Compiler().compile_source(program, target=Target.PYTHON)
if not result.ok:
    raise RuntimeError(result.errors)

output = StringIO()
with redirect_stdout(output):
    exec(compile(result.python_src, "tiers.py", "exec"), {"__name__": "__main__"})
actual = output.getvalue().splitlines()
expected = ["1", "2", "2", "3", "3", "1"]
if actual != expected:
    raise AssertionError(f"Expected {expected}, got {actual}")
print(" ".join(actual))
