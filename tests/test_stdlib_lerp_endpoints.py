from pathlib import Path
import subprocess
import sys


def test_lerp_preserves_endpoints_and_interpolates(tmp_path):
    math = Path(__file__).resolve().parents[1] / "stdlib" / "math.ltl"
    source = math.read_text(encoding="utf-8")
    start = source.index("pub fn lerp(")
    function = source[start:source.index("\n}", start) + 2]
    program = tmp_path / "lerp.ltl"
    program.write_text(function + """
print(lerp(10000000000000000.0, 1.0, 1.0))
print(lerp(10000000000000000.0, 1.0, 0.0))
print(lerp(8.0, 2.0, 0.5))
""", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(program)],
        capture_output=True, text=True, check=True,
    )
    assert list(map(float, result.stdout.split())) == [1.0, 1e16, 5.0]
