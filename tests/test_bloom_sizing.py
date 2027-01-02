"""Regression for #1706: execute the actual isolated stdlib sizing function.

The probability checks are independent-uniform-hashing sizing models, not
empirical membership rates or guarantees for the module's double hashing.
"""
import math
from pathlib import Path
import unittest
from lateralus_lang.parser import parse
from lateralus_lang.codegen.python import transpile_to_python

class BloomSizingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=(Path(__file__).resolve().parents[1]/'stdlib'/'bloom.ltl').read_text(encoding='utf-8')
        function=source[source.index('pub fn optimal_params'):source.index('// -- Hashing')]
        namespace={'__name__':'bloom_sizing_test'}
        exec(transpile_to_python(parse(function)),namespace)
        cls.params=staticmethod(namespace['optimal_params'])

    def test_pinned_vectors(self):
        for rate,expected in [(100,[6001,4]),(50,[7501,5]),(10,[10501,7]),(1,[15001,10])]:
            self.assertEqual(self.params(1000,rate),expected)

    def test_all_supported_rates_and_small_counts_meet_sizing_model(self):
        for n in (1,2,3,7,31,1000,1000000):
            for ppt in range(1,1001):
                m,k=self.params(n,ppt)
                self.assertIsInstance(m,int);self.assertIsInstance(k,int)
                # log1p/expm1 remain stable when n and m are large.
                occupancy=-math.expm1(n*k*math.log1p(-1/m))
                self.assertLessEqual(occupancy**k,ppt/1000+1e-14)
                self.assertLessEqual((-math.expm1(-n*k/m))**k,ppt/1000+1e-14)

    def test_stricter_target_never_reduces_memory(self):
        previous=0
        for ppt in range(1000,0,-1):
            m,k=self.params(1000,ppt)
            self.assertGreaterEqual(m,previous);previous=m

    def test_clamps_and_integer_return(self):
        self.assertEqual(self.params(0,0),self.params(1,1))
        self.assertEqual(self.params(-10,-2),self.params(1,1))
        self.assertEqual(self.params(5,5000),self.params(5,1000))

if __name__=='__main__':unittest.main()
