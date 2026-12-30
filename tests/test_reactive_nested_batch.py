"""Regression tests for nested batch() contexts (#2923)."""
from lateralus_lang.reactive import Effect, Signal, batch


def test_nested_batch_defers_effect_until_outer_exit():
    start, end = Signal(1), Signal(5)
    seen = []
    watch = Effect(lambda: seen.append((start(), end())))
    try:
        with batch():
            with batch():
                start.set(10)
            assert seen == [(1, 5)]
            end.set(15)
            assert seen == [(1, 5)]
        assert seen == [(1, 5), (10, 15)]
    finally:
        watch.dispose()


def test_triple_nested_batch_flushes_once():
    a, b = Signal(0), Signal(0)
    seen = []
    watch = Effect(lambda: seen.append((a(), b())))
    try:
        with batch():
            with batch():
                with batch():
                    a.set(1)
                b.set(2)
            assert seen == [(0, 0)]
        assert seen == [(0, 0), (1, 2)]
    finally:
        watch.dispose()


def test_exception_in_nested_batch_keeps_outer_batch_intact():
    start, end = Signal(1), Signal(5)
    seen = []
    watch = Effect(lambda: seen.append((start(), end())))
    try:
        with batch():
            try:
                with batch():
                    start.set(10)
                    raise RuntimeError("boom")
            except RuntimeError:
                pass
            end.set(15)
            assert seen == [(1, 5)]
        assert seen == [(1, 5), (10, 15)]
    finally:
        watch.dispose()
