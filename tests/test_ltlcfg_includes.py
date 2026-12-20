from lateralus_lang.ltlcfg import load_config, parse_config


def test_file_include_is_relative_to_the_containing_file(tmp_path, monkeypatch):
    project = tmp_path / "project"
    shared = project / "shared"
    shared.mkdir(parents=True)
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    config = project / "app.ltlcfg"
    config.write_text("!include shared/defaults.ltlcfg\n", encoding="utf-8")
    (shared / "defaults.ltlcfg").write_text("!include theme.ltlcfg\n", encoding="utf-8")
    (shared / "theme.ltlcfg").write_text('[ui]\ncolor = "blue"\n', encoding="utf-8")
    (launcher / "theme.ltlcfg").write_text('[ui]\ncolor = "red"\n', encoding="utf-8")
    monkeypatch.chdir(launcher)

    assert load_config(config).get("ui.color") == "blue"
    assert parse_config("!include theme.ltlcfg").get("ui.color") == "red"
