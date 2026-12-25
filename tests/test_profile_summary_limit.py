from lateralus_lang.profiler import ProfileResult


def test_summary_includes_every_selected_function():
    rows = [
        dict(name=f"fn_{index:02}", calls=1, tottime=0.01, cumtime=0.02)
        for index in range(25)
    ]
    output = ProfileResult("sample.ltl", 1.0, rows, 0.0, 25).summary()
    assert [line.split()[0] for line in output.splitlines() if "fn_" in line] == [
        row["name"] for row in rows
    ]
