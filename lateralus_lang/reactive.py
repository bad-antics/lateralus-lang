# =======================================================================
# Lateralus — Reactive Extensions (Reactive.py)
# =======================================================================
# Copyright (c) 2025-2026 bad-antics. All rights reserved.
# =======================================================================

class Observable:
    def __init__(self, subscribe_fn):
        self._subscribe_fn = subscribe_fn

    def subscribe(self, on_next=None, on_error=None, on_complete=None):
        return self._subscribe_fn(on_next=on_next, on_error=on_error, on_complete=on_complete)

    @classmethod
    def of(cls, *items):
        def subscribe(on_next=None, on_error=None, on_complete=None):
            try:
                for item in items:
                    if on_next:
                        on_next(item)
                if on_complete:
                    on_complete()
            except Exception as e:
                if on_error:
                    on_error(e)
            return lambda: None
        return cls(subscribe)

    def take(self, count: int):
        def subscribe(on_next=None, on_error=None, on_complete=None):
            taken = [0]
            _completed = [False]

            def safe_complete():
                if not _completed[0]:
                    _completed[0] = True
                    if on_complete:
                        on_complete()

            def safe_error(err):
                if not _completed[0]:
                    _completed[0] = True
                    if on_error:
                        on_error(err)

            def handle_next(item):
                if _completed[0]:
                    return
                if taken[0] < count:
                    taken[0] += 1
                    if on_next:
                        on_next(item)
                    if taken[0] >= count:
                        safe_complete()

            def handle_complete():
                safe_complete()

            return self.subscribe(
                on_next=handle_next,
                on_error=safe_error,
                on_complete=handle_complete
            )
        return Observable(subscribe)

    def buffer(self, count: int):
        def subscribe(on_next=None, on_error=None, on_complete=None):
            buf = []

            def handle_next(item):
                buf.append(item)
                if len(buf) >= count:
                    batch = list(buf)
                    buf.clear()
                    if on_next:
                        on_next(batch)

            def handle_complete():
                if buf:
                    batch = list(buf)
                    buf.clear()
                    if on_next:
                        on_next(batch)
                if on_complete:
                    on_complete()

            return self.subscribe(
                on_next=handle_next,
                on_error=on_error,
                on_complete=handle_complete
            )
        return Observable(subscribe)

    def to_list(self):
        items = []
        self.subscribe(
            on_next=items.append,
            on_error=lambda e: None,
            on_complete=lambda: None
        )
        return items