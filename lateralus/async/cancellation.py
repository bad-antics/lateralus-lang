import threading
from typing import Callable, List, Optional

class CancellationToken:
    """A thread-safe cancellation token supporting async structured concurrency."""

    def __init__(self) -> None:
        self._is_cancelled = False
        self._callbacks: List[Callable[[], None]] = []
        self._lock = threading.RLock()
        self._notifying = False

    @property
    def is_cancelled(self) -> bool:
        with self._lock:
            return self._is_cancelled

    def cancel(self) -> None:
        callbacks_to_run: List[Callable[[], None]] = []
        with self._lock:
            if self._is_cancelled:
                return
            self._is_cancelled = True
            self._notifying = True
            callbacks_to_run = list(self._callbacks)
            self._callbacks.clear()

        # Run callbacks outside the lock to prevent deadlocks when callbacks
        # re-enter the token or call methods on it.
        try:
            for cb in callbacks_to_run:
                try:
                    cb()
                except Exception:
                    # Log or suppress callback exceptions to ensure all callbacks run
                    pass
        finally:
            with self._lock:
                self._notifying = False

    def on_cancel(self, callback: Callable[[], None]) -> Optional[Callable[[], None]]:
        """Register a callback to be invoked when the token is cancelled.
        
        If the token is already cancelled, the callback is invoked immediately (safely,
        outside any inner lock if re-entered). Returns a deregistration handle or None.
        """
        run_immediately = False
        with self._lock:
            if self._is_cancelled:
                run_immediately = True
            else:
                self._callbacks.append(callback)

        if run_immediately:
            try:
                callback()
            except Exception:
                pass
            return None

        def deregister() -> None:
            with self._lock:
                if not self._is_cancelled:
                    try:
                        self._callbacks.remove(callback)
                    except ValueError:
                        pass

        return deregister