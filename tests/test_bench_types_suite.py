"""Regression tests for the types benchmark suite (#2885)."""
from lateralus_lang.bench import bench_type_system


def test_types_suite_records_all_ten_measurements():
    suite = bench_type_system(1)
    assert len(suite.results) == 10
    names = [r.name for r in suite.results]
    assert "int <: float" in names
    assert "int <: int|str" in names
    assert "env lookup (100 vars)" in names
    for r in suite.results:
        assert r.iterations == 1
        assert r.total_time >= 0
