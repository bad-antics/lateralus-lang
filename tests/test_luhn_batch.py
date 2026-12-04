"""Independent checksum checks and differential tests for the native example."""
import importlib.util
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("luhn_reference", ROOT / "examples/luhn_batch.py")
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


def string_oracle(number: int) -> bool:
    """Independent left-to-right, string-based Luhn implementation."""
    if not 0 <= number <= reference.MAX_IDENTIFIER:
        return False
    digits = [int(character) for character in str(number)]
    parity = len(digits) % 2
    total = sum((2 * digit - 9 if digit >= 5 else 2 * digit)
                if index % 2 == parity else digit
                for index, digit in enumerate(digits))
    return total % 10 == 0


def compiler_command() -> list[str]:
    """Use an explicit compiler, a system compiler, or the optional Zig wheel."""
    if os.environ.get("LUHN_CC"):
        return shlex.split(os.environ["LUHN_CC"])
    for executable in ("cc", "gcc", "clang"):
        if shutil.which(executable):
            return [executable]
    if importlib.util.find_spec("ziglang"):
        return [sys.executable, "-m", "ziglang", "cc"]
    raise unittest.SkipTest("Native tests require a C99 compiler (set LUHN_CC).")


def build_native(source: Path, output: Path) -> None:
    """Compile the unchanged C emitted by the language's public CLI."""
    c_source = output.with_suffix(".c")
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, "-m", "lateralus_lang", "c", str(source),
                    "-o", str(c_source)], cwd=ROOT, env=environment,
                   capture_output=True, check=True, timeout=60)
    subprocess.run(compiler_command() + ["-O2", "-std=c99", str(c_source), "-o", str(output)],
                   cwd=ROOT, capture_output=True, check=True, timeout=180)


class LuhnReferenceTests(unittest.TestCase):
    def test_pinned_vectors(self):
        for number, expected in [(0, True), (18, True), (19, False), (1230, True),
                                 (1231, False), (79927398713, True), (79927398714, False),
                                 (-1, False), (10000000000000, False)]:
            with self.subTest(number=number):
                self.assertEqual(reference.valid(number), expected)

    def test_exhaustive_small_numbers_and_seeded_long_numbers(self):
        rng = random.Random(60204)
        numbers = list(range(10000)) + [rng.randrange(10**13) for _ in range(2000)]
        for number in numbers:
            self.assertEqual(reference.valid(number), string_oracle(number), number)

    def test_generated_digit_and_all_single_digit_replacements(self):
        rng = random.Random(35)
        for length in range(1, 13):
            for _ in range(20):
                payload = rng.randrange(10 ** (length - 1), 10**length)
                candidate = payload * 10 + reference.check_digit(payload)
                self.assertTrue(string_oracle(candidate))
                text = str(candidate)
                for index, original in enumerate(text):
                    for digit in "0123456789":
                        if digit != original:
                            mutated = int(text[:index] + digit + text[index + 1:])
                            self.assertFalse(reference.valid(mutated), (text, index, digit))


class LuhnNativeTests(unittest.TestCase):
    def test_native_batch_matches_python_byte_for_byte(self):
        compiler_command()
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / ("luhn.exe" if os.name == "nt" else "luhn")
            build_native(ROOT / "examples/luhn_batch.ltl", executable)
            actual = subprocess.check_output([str(executable)], timeout=60)
            expected = subprocess.check_output([sys.executable, str(ROOT / "examples/luhn_batch.py")], timeout=60)
            self.assertEqual(actual, expected)

    def test_native_and_interpreter_against_independent_oracle(self):
        compiler_command()
        prefix = (ROOT / "examples/luhn_batch.ltl").read_text(encoding="utf-8").split("fn main()")[0]
        rng = random.Random(60204)
        extras = [-1, 9999999999999, 10000000000000, 79927398713, 79927398714]
        extras += [rng.randrange(10**13) for _ in range(100)]
        body = "fn main() -> int {\n let i: int = 0\n while i < 10000 { emit_vector(i) i = i + 1 }\n"
        body += "\n".join(f" emit_vector({number})" for number in extras)
        body += "\n return 0\n}\nmain()\n"
        numbers = list(range(10000)) + extras
        expected = "".join(f"{number}:{int(string_oracle(number))}\n" for number in numbers)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "vectors.ltl"
            executable = Path(directory) / ("vectors.exe" if os.name == "nt" else "vectors")
            source.write_text(prefix + body, encoding="utf-8")
            build_native(source, executable)
            native = subprocess.check_output([str(executable)], text=True, timeout=60)
            environment = dict(os.environ, PYTHONIOENCODING="utf-8",
                               PYTHONPATH=str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", ""))
            interpreted = subprocess.check_output([sys.executable, "-m", "lateralus_lang", "run", str(source)],
                                                  cwd=ROOT, env=environment, text=True, timeout=60)
            self.assertEqual(native, expected)
            self.assertEqual(interpreted, expected)


if __name__ == "__main__":
    unittest.main()
