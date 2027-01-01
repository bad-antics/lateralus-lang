"""Exercise the actual native binary, including the streaming parser."""
import shutil
import subprocess
import sys

import pytest

from benchmarks.bench_print_size import REFERENCE, build

HEADER = b"width,height,meets_ppi,crop_x,crop_y\n"


@pytest.fixture(scope="module")
def native(tmp_path_factory):
    if not shutil.which("cc"):
        pytest.skip("print-size benchmark requires cc")
    return build(tmp_path_factory.mktemp("print-size"))


def run(command, data):
    return subprocess.run(command, input=data, capture_output=True, timeout=15)


def test_examples(native):
    data = b"\n1800 1200\r\n1799\t1200\r2400 1800\n\n+1800 02400\n12 12"
    expected = (HEADER + b"1800,1200,1,0,0\n1799,1200,0,2,2\n2400,1800,1,0,200\n"
                b"1800,2400,1,200,0\n12,12,0,0,4\n")
    for cmd in (native, [sys.executable, REFERENCE]):
        result = run(cmd, data)
        assert (result.returncode, result.stdout, result.stderr) == (0, expected, b"")


def test_boundaries(native):
    pairs = [(w, h) for w in range(1770, 1830) for h in range(1170, 1230)]
    pairs += [(h, w) for w, h in pairs] + [(2147483647, 2147483647), (3, 2), (2, 3)]
    data = "".join(f"{w} {h}\n" for w, h in pairs).encode()
    result = run(native, data)
    reference = run([sys.executable, REFERENCE], data)
    assert reference.returncode == result.returncode == 0
    assert result.stdout == reference.stdout
    assert result.stdout.count(b"\n") == len(pairs) + 1


@pytest.mark.parametrize("bad", [b"1 1", b"0 1", b"1", b"1 2 3", b"1+2", b"1x 3",
                                 b"-3 2", b"1_000 600", b"2147483648 6", b"00000000003 2"])
def test_errors_preserve_completed_rows(native, bad):
    for cmd in (native, [sys.executable, REFERENCE]):
        result = run(cmd, b"3 2\n\n" + bad + b"\n3 2\n")
        assert result.returncode == 2
        assert result.stdout == HEADER + b"3,2,0,0,0\n"
        assert result.stderr.startswith(b"line 3: ")
