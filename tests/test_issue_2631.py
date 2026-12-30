import pytest
from lateralus_lang.bench import bench_markup_engine

@pytest.mark.parametrize("iterations,medium", [(1, 1), (4, 1), (10, 2)])
def test_markup_benchmark_runs_every_case(iterations, medium):
    suite = bench_markup_engine(iterations)
    assert [case.iterations for case in suite.results] == [iterations, medium, iterations, medium]
