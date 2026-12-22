import shutil
import subprocess

import pytest

from lateralus_lang.codegen.javascript import transpile_to_js


def test_javascript_addition_keeps_lists_and_scalar_values(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for JavaScript runtime checks")
    source = """
let mut values = []
for i in [0, 1, 2] {
    values = values + [i]
}
println(values[1] + 1)
println("label" + " text")
"""
    output = tmp_path / "program.mjs"
    output.write_text(transpile_to_js(source), encoding="utf-8")
    result = subprocess.run([node, str(output)], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["2", "label text"]
