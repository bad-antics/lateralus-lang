"""Tests for the examples/rosetta/ task collection (rosetta-20 bounty)."""
import contextlib
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target

ROOT = pathlib.Path(__file__).parent.parent
ROSETTA = ROOT / "examples" / "rosetta"

NEW_TASKS = [
    "adler32",
    "base64",
    "bfs",
    "binary_search",
    "crc32",
    "csv_parse",
    "dijkstra",
    "fnv_hash",
    "hex_dump",
    "kmp_search",
    "lzw_compression",
    "md5",
    "merge_sort",
    "palindrome",
    "quicksort",
    "rot13",
    "run_length_encoding",
    "sha256",
    "towers_of_hanoi",
    "url_encoding",
]


def _run_file(path: pathlib.Path) -> str:
    src = path.read_text()
    result = Compiler().compile_source(src, target=Target.PYTHON, filename=path.name)
    assert result.ok, f"{path.name} failed to compile: {result.errors}"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(result.python_src, {"__builtins__": __builtins__})
    return buf.getvalue()


@pytest.mark.parametrize("task", NEW_TASKS)
def test_rosetta_task_runs(task):
    path = ROSETTA / f"{task}.ltl"
    assert path.exists(), f"Missing examples/rosetta/{task}.ltl"
    src = path.read_text()
    assert src.startswith("// Rosetta Code"), "Missing Rosetta header"
    assert "fn main(" in src, "Missing main()"
    assert _run_file(path).strip(), f"{task}.ltl produced no output"


@pytest.mark.parametrize("task", NEW_TASKS)
def test_rosetta_readme_maps_task_to_url(task):
    readme = (ROSETTA / "README.md").read_text()
    row = next((line for line in readme.splitlines()
                if f"[`{task}.ltl`]({task}.ltl)" in line), None)
    assert row is not None, f"README is missing {task}.ltl"
    assert "https://rosettacode.org/wiki/" in row, f"README row for {task} lacks Rosetta URL"


def test_rosetta_collection_has_at_least_20_new_tasks():
    files = {p.stem for p in ROSETTA.glob("*.ltl")}
    assert set(NEW_TASKS) <= files
    assert len(files) >= 31
