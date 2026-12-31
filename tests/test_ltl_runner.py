from lateralus_lang.test_runner import run_ltl_test


def test_run_ltl_test_executes_test_function(tmp_path):
    file = tmp_path / "example.ltl"
    file.write_text(
        '@test\nfn succeeds() { return 1 }\n'
        '@test\nfn fails() { throw ValueError("expected failure") }\n',
        encoding="utf-8",
    )

    passing = run_ltl_test(file, "succeeds")
    failing = run_ltl_test(file, "fails")

    assert passing.passed, passing.error
    assert not failing.passed
    assert failing.error == "Non-zero exit code"
