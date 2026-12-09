"""
tests/test_profiler_entrypoint.py — Regression test for lateralus_lang.profiler

Fixes #1032: `python -m lateralus_lang.profiler program.ltl` failed before the
program ran because profile_file called `compiler.run(...)`, which does not
exist on Compiler (the method is `run_source`). profile_file raised
AttributeError instead of returning a profile.
"""
import textwrap

import pytest

from lateralus_lang.profiler import LateralusProfiler, ProfileResult


@pytest.mark.e2e
def test_profile_file_returns_result(tmp_path):
    prog = tmp_path / "profile-me.ltl"
    prog.write_text(
        "fn twice(x: int) -> int { return x * 2 }\nprint(twice(21))\n"
    )
    # Before the fix this raised AttributeError: 'Compiler' object has no
    # attribute 'run'. It must now return a ProfileResult.
    result = LateralusProfiler().profile_file(str(prog))
    assert isinstance(result, ProfileResult)
    assert result.file == str(prog)
    assert isinstance(result.function_stats, list)
    assert result.total_time >= 0.0
