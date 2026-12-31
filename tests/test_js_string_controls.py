import shutil
import subprocess

import pytest

from lateralus_lang.codegen.javascript import transpile_to_js


def test_js_literal_escapes_carriage_return_and_nul(tmp_path):
    source = r'let record = "item,qty\r\n\0"'
    generated = transpile_to_js(source)
    assert r'"item,qty\r\n\u0000"' in generated

    node = shutil.which("node")
    if node is None:
        return
    script = tmp_path / "rows.mjs"
    script.write_text(generated + "\nprocess.stdout.write(record);\n", encoding="utf-8")
    assert subprocess.check_output([node, str(script)]) == b"item,qty\r\n\0"
