from lateralus_lang import formatter


def test_main_deduplicates_overlapping_paths(tmp_path, monkeypatch, capsys):
    sample = tmp_path / "demo.ltl"
    sample.write_text("// demo   \n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        formatter.sys,
        "argv",
        ["ltlfmt", "--diff", ".", "demo.ltl", "demo.ltl"],
    )

    formatter.main()

    output = capsys.readouterr().out
    assert output.count("--- demo.ltl") == 1
    assert output.count("+++ demo.ltl") == 1
