"""Regression tests for emitted Python `ndiff` and `gradient` sample spacing (#2935)."""

import ast
import pathlib
import unittest


def _load_emitted_helpers() -> dict:
    """Load emitted `ndiff` and `gradient` definitions from PythonCodeGen."""
    try:
        from lateralus_lang.codegen.python import PythonCodeGen

        gen = PythonCodeGen()
        gen._emit_runtime()
        code = str(gen._w)
    except TypeError:
        # Fallback for Python < 3.10 where dataclass(kw_only=True) in ast_nodes is unavailable.
        src_path = pathlib.Path(__file__).resolve().parents[1] / "lateralus_lang" / "codegen" / "python.py"
        tree = ast.parse(src_path.read_text(encoding="utf-8"))
        emitted_lines = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.AugAssign)
                and isinstance(node.op, ast.Add)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                emitted_lines.append(node.value.value)
        # Extract only the `ndiff` and `gradient` helper blocks
        blocks = []
        capturing = False
        for line in emitted_lines:
            if line.startswith(("def ndiff(", "def gradient(")):
                capturing = True
                blocks.append(line)
            elif capturing and (line.startswith("    ") or line == ""):
                blocks.append(line)
            else:
                capturing = False
        code = "\n".join(blocks)

    ns: dict = {}
    exec(code, ns)  # noqa: S102
    return ns


class TestCodegenNdiffSpacing(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ns = _load_emitted_helpers()
        cls.ndiff = staticmethod(cls.ns["ndiff"])
        cls.gradient = staticmethod(cls.ns["gradient"])

    def test_ndiff_identity_at_large_magnitudes(self) -> None:
        for x in (0.0, 1e7, 1e8, 1e9, -1e9):
            with self.subTest(x=x):
                self.assertEqual(self.ndiff(lambda t: t, x, 1e-7), 1.0)

    def test_ndiff_linear_and_constant_at_1e9(self) -> None:
        self.assertEqual(self.ndiff(lambda t: 2.0 * t, 1e9, 1e-7), 2.0)
        self.assertEqual(self.ndiff(lambda t: 42.0, 1e9, 1e-7), 0.0)

    def test_ndiff_quadratic_normal_scale(self) -> None:
        self.assertAlmostEqual(self.ndiff(lambda t: t * t, 2.0, 1e-7), 4.0, places=5)

    def test_gradient_vector_uses_measured_span(self) -> None:
        g = self.gradient(lambda v: v[0] + 2.0 * v[1], [1e9, -1e9], 1e-7)
        self.assertEqual(g, [1.0, 2.0])

    def test_gradient_scalar_delegates_to_ndiff(self) -> None:
        self.assertEqual(self.gradient(lambda t: t, 1e9, 1e-7), 1.0)


if __name__ == "__main__":
    unittest.main()
