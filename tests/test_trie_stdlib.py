import subprocess
import sys
from pathlib import Path


def test_empty_prefix_requires_a_stored_key(tmp_path):
    root = Path(__file__).resolve().parents[1]
    module = (root / "stdlib" / "trie.ltl").read_text(encoding="utf-8")
    source = tmp_path / "trie.ltl"
    source.write_text(module + """
let trie = new()
println(has_prefix(trie, ""))
trie["children"]["c"] = new()
trie["children"]["c"]["is_end"] = true
println(has_prefix(trie, ""))
let empty_key = insert(new(), "", true)
println(has_prefix(empty_key, ""))
""", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lateralus_lang", "run", str(source)],
        cwd=root, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["False", "True", "True"]
