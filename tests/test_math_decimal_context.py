import subprocess
import sys


def test_import_preserves_decimal_context():
    subprocess.run([sys.executable, "-c", """
from decimal import Decimal, getcontext, ROUND_HALF_EVEN
getcontext().prec = 17
getcontext().rounding = ROUND_HALF_EVEN
import lateralus_lang.math_engine
assert getcontext().prec == 17
assert Decimal("1.005").quantize(Decimal("0.01")) == Decimal("1.00")
"""], check=True)
