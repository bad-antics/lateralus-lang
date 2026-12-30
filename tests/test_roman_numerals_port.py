from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


REFERENCE = Path(__file__).parents[1] / "examples" / "ports" / "roman_numerals" / "reference.py"
SPEC = spec_from_file_location("roman_numerals_reference", REFERENCE)
assert SPEC is not None and SPEC.loader is not None
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_all_supported_integers_round_trip():
    for number in range(1, 4000):
        numeral = MODULE.encode(number)
        assert numeral
        assert MODULE.decode(numeral) == number


def test_invalid_and_noncanonical_forms_are_rejected():
    for numeral in ("", "IIII", "VX", "IM", "MMMM", "ABC"):
        assert MODULE.decode(numeral) == 0
