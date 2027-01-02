"""Regression coverage for scientific-notation string inputs to LTLNumber."""

import unittest
from decimal import Decimal

from lateralus_lang.math_engine import LTLNumber


class ScientificNotationStringTests(unittest.TestCase):
    def test_unsigned_positive_exponent(self):
        value = LTLNumber("1e3").value
        self.assertEqual(value, Decimal("1e3"))
        self.assertIsInstance(value, Decimal)

    def test_signed_negative_exponent(self):
        value = LTLNumber("-2E-3").value
        self.assertEqual(value, Decimal("-2E-3"))
        self.assertIsInstance(value, Decimal)

    def test_decimal_point_exponent_still_works(self):
        self.assertEqual(LTLNumber("1.25e2").value, Decimal("1.25e2"))

    def test_integer_string_remains_exact_integer(self):
        value = LTLNumber("123456789012345678901234567890").value
        self.assertEqual(value, 123456789012345678901234567890)
        self.assertIsInstance(value, int)

    def test_bad_numeric_text_still_fails(self):
        with self.assertRaises(ValueError):
            LTLNumber("not-a-number")


if __name__ == "__main__":
    unittest.main()
