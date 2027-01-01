"""
tests/test_reactive_buffer_reentrant.py — buffer must not re-emit on reentrant emit (#3349)

A batch consumer that synchronously queues the next item (or completes the
source) used to see a batch larger than the configured limit, including items
it had already handled, because the observer was called before the buffer was
cleared. The full batch must be snapshotted and the buffer cleared before user
code runs.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.reactive import Observable, Subject


class TestBufferReentrant:
    def test_reentrant_emit_delivers_each_item_once(self):
        s = Subject()
        out = []
        def receive(batch):
            out.append(batch)
            if len(out) == 1:
                s.emit(30)
        s.as_observable().buffer(2).subscribe(receive)
        s.emit(1); s.emit(2); s.emit(3); s.complete()
        assert out == [[1, 2], [30, 3]]

    def test_reentrant_complete_flushes_once(self):
        # A reentrant complete() must not flush the same batch a second time.
        s = Subject()
        out = []
        def receive(batch):
            out.append(batch)
            if len(out) == 1:
                s.complete()
        s.as_observable().buffer(2).subscribe(receive)
        s.emit(1); s.emit(2)
        assert out[0] == [1, 2]
        assert out.count([1, 2]) == 1

    def test_plain_buffer_still_chunks(self):
        result = []
        Observable.of(1, 2, 3, 4, 5, 6).buffer(2).subscribe(result.append)
        assert result == [[1, 2], [3, 4], [5, 6]]

    def test_partial_final_batch(self):
        result = []
        Observable.of(1, 2, 3).buffer(2).subscribe(result.append)
        assert result == [[1, 2], [3]]
