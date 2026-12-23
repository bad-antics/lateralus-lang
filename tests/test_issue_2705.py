from pathlib import Path

from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.parser import parse

def test_mix_preserves_shared_channel_values(capsys):
    module = Path(__file__).resolve().parents[1] / "stdlib" / "color.ltl"
    source = module.read_text(encoding="utf-8") + """
println(mix(3, 3, 0.3))
println(mix(3, 16776963, 0.3))
"""
    exec(transpile_to_python(parse(source)), {})
    assert capsys.readouterr().out.splitlines() == ["3", "5000195"]
