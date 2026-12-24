import shutil
import subprocess
import sys

import pytest

from lateralus_lang.codegen.javascript import transpile_to_js


SOURCE = '''
fn main() {
    print("A")
    io.print("B")
    io.println("C")
    println("D")
}
'''


def test_js_entry_point_is_optional_and_runs_once():
    assert not transpile_to_js(SOURCE).endswith("main();\n")
    assert transpile_to_js(SOURCE, run_main=True).rstrip().endswith("main();")
    assert transpile_to_js(SOURCE + "main()\n", run_main=True).count("main();") == 1


@pytest.mark.parametrize("target,runner", [("py", sys.executable), ("js", "node")])
def test_cli_print_output(tmp_path, target, runner):
    if shutil.which(runner) is None:
        pytest.skip(f"{runner} is unavailable")
    source = tmp_path / "sample.ltl"
    source.write_text(SOURCE, encoding="utf-8")
    output = tmp_path / ("sample.mjs" if target == "js" else "sample.py")
    subprocess.run(
        [sys.executable, "-m", "lateralus_lang", target, str(source), "-o", str(output)],
        check=True,
        capture_output=True,
    )
    assert subprocess.check_output([runner, str(output)], text=True) == "ABC\nD\n"
