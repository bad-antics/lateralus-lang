"""
tests/test_cancel_token_reentrant.py — on_cancel must not deadlock on re-entry (#3344)

Registering a cancellation callback on an already-cancelled token used to
deadlock if the callback re-entered the token, because on_cancel invoked the
callback while holding a non-reentrant lock. The normal cancel() path already
calls callbacks outside the lock, so on_cancel must do the same.
"""
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from lateralus_lang.async_runtime import CancellationToken


class TestOnCancelReentrant:
    def test_late_callback_calls_cancel(self):
        token = CancellationToken()
        token.cancel("shutdown")
        seen = []
        def callback(reason):
            token.cancel("ignored")  # idempotent, but re-enters the token
            seen.append(reason)
        worker = threading.Thread(target=token.on_cancel, args=(callback,), daemon=True)
        worker.start()
        worker.join(timeout=1)
        assert not worker.is_alive(), "on_cancel deadlocked"
        assert seen == ["shutdown"]
        assert token.reason == "shutdown"

    def test_late_callback_registers_another_callback(self):
        token = CancellationToken()
        token.cancel("shutdown")
        outer = []
        inner = []
        def callback(reason):
            token.on_cancel(lambda r: inner.append(r))  # re-enters on_cancel
            outer.append(reason)
        worker = threading.Thread(target=token.on_cancel, args=(callback,), daemon=True)
        worker.start()
        worker.join(timeout=1)
        assert not worker.is_alive(), "on_cancel deadlocked"
        assert outer == ["shutdown"]
        assert inner == ["shutdown"]

    def test_early_and_late_receive_reason_once(self):
        token = CancellationToken()
        early = []
        late = []
        token.on_cancel(lambda r: early.append(r))   # registered before cancel
        token.cancel("shutdown")
        assert early == ["shutdown"]
        token.on_cancel(lambda r: late.append(r))     # registered after cancel
        assert late == ["shutdown"]
        assert token.reason == "shutdown"
