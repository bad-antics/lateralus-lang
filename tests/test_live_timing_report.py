from types import SimpleNamespace

from lateralus_lang import profiler


def test_live_report_uses_one_clock_snapshot_for_nested_blocks(monkeypatch):
    now = 100.0
    monkeypatch.setattr(profiler, "time", SimpleNamespace(perf_counter=lambda: now))
    sampler = profiler.LateralusProfiler()
    sampler.begin_timing("build")
    now = 101.0
    sampler.begin_timing("parse")
    now = 103.0

    report = sampler.timing_report()
    assert "build: 3000.00ms (self: 1000.00ms)" in report
    assert "parse: 2000.00ms (self: 2000.00ms)" in report

    sampler.end_timing()
    now = 104.0
    assert "build: 4000.00ms (self: 2000.00ms)" in sampler.timing_report()
    assert sampler.end_timing() == 4.0
