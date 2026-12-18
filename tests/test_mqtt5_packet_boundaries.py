"""Run the same Lateralus module and example used in the MQTT tutorial."""

from pathlib import Path

from lateralus_lang import Target, compile_source


def test_mqtt5_packet_boundaries(capsys):
    root = Path(__file__).resolve().parents[1]
    module = root / "stdlib" / "mqtt5.ltl"
    example = root / "examples" / "mqtt5_packet_boundaries.ltl"
    source = "\n".join(path.read_text(encoding="utf-8") for path in (module, example))
    result = compile_source(source, filename=example.name, target=Target.PYTHON)
    assert result.ok, result.errors
    assert result.python_src is not None
    exec(result.python_src, {"__name__": "__main__"})
    assert capsys.readouterr().out.splitlines() == ["[9, 2]", "[129, 131]"]
