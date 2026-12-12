import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
RATIONAL = REPO_ROOT / "stdlib" / "rational.ltl"


def _run_lateralus(command: str, source: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "lateralus_lang", command, str(source)],
        cwd=REPO_ROOT, env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True, text=True, timeout=30,
    )


def test_rational_module_passes_check():
    result = _run_lateralus("check", RATIONAL)
    assert result.returncode == 0, result.stdout + result.stderr


def test_rational_arithmetic_is_exact(tmp_path):
    example = tmp_path / "example.ltl"
    example.write_text(RATIONAL.read_text(encoding="utf-8") + """
fn main() {
    let a = makeRational(1, 6)
    let b = makeRational(1, 3)
    let sum = addRational(a, b)
    let difference = subRational(a, b)
    let product = mulRational(a, b)
    let negative = makeRational(1, -2)
    let zero = makeRational(0, -3)
    let large = makeRational(18014398509481986, 2)
    assert_eq(sum.numerator, 1)
    assert_eq(sum.denominator, 2)
    assert_eq(difference.numerator, -1)
    assert_eq(difference.denominator, 6)
    assert_eq(product.numerator, 1)
    assert_eq(product.denominator, 18)
    assert_eq(negative.numerator, -1)
    assert_eq(negative.denominator, 2)
    assert_eq(zero.numerator, 0)
    assert_eq(zero.denominator, 1)
    assert_eq(large.numerator, 9007199254740993)
}
""", encoding="utf-8")
    result = _run_lateralus("run", example)
    assert result.returncode == 0, result.stdout + result.stderr


def test_rational_rejects_zero_denominator(tmp_path):
    example = tmp_path / "example.ltl"
    example.write_text(
        RATIONAL.read_text(encoding="utf-8") + "\nfn main() { makeRational(1, 0) }\n",
        encoding="utf-8",
    )
    result = _run_lateralus("run", example)
    assert result.returncode != 0
    assert "Denominator cannot be zero" in result.stderr
