from pathlib import Path

from lateralus_lang.codegen.python import transpile_to_python
from lateralus_lang.parser import parse


def test_suffix_array_sorts_rank_pairs_without_quadratic_work():
    module = Path(__file__).resolve().parents[1] / "stdlib" / "suffix_array.ltl"
    namespace = {}
    exec(transpile_to_python(parse(module.read_text(encoding="utf-8"))), namespace)
    compare = namespace["sa_cmp_pair"]
    comparisons = 0

    def count_comparison(*args):
        nonlocal comparisons
        comparisons += 1
        return compare(*args)

    namespace["sa_cmp_pair"] = count_comparison
    text = "b" * 256 + "a" * 256
    assert namespace["build"](text) == sorted(range(len(text)), key=lambda index: text[index:])
    assert comparisons < 40_000
    for sample in ("", "a", "aaaaa", "banana", "水山水"):
        assert namespace["build"](sample) == sorted(
            range(len(sample)), key=lambda index: sample[index:],
        )
