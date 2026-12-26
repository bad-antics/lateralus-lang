from typing import Generic, TypeVar, List, Callable, Optional

T = TypeVar('T')

class Subscription:
    def __init__(self, unsubscribe_fn: Callable[[], None]):
        self._unsubscribe_fn = unsubscribe_fn
        self._closed = False

    def unsubscribe(self) -> None:
        if not self._closed:
            self._closed = True
            self._unsubscribe_fn()

    @property
    py_closed = property(lambda self: self._closed)


class ReplaySubject(Generic[T]):
    def __init__(self, buffer_size: Optional[int] = None):
        self._buffer_size = buffer_size
        self._buffer: List[T] = []
        self._subscribers: List[Callable[[T], None]] = []
        self._is_emitting = False

    def subscribe(self, observer: Callable[[T], None]) -> Subscription:
        # Register the subscriber first so that reentrant subscribes or emits
        # during replay safely capture this subscriber or maintain correct ordering.
        self._subscribers.append(observer)

        unsubscribed = False
        def unsubscribe() -> None:
            nonlocal unsubscribed
            if not unsubscribed:
                unsubscribed = True
                if observer in self._subscribers:
                    self._subscribers.remove(observer)

        handle = Subscription(unsubscribe)

        try:
            # Replay buffered values to the new subscriber safely
            for item in list(self._buffer):
                observer(item)
        except Exception:
            # Ensure handle is valid and cleanup occurs if replay raises an error
            unsubscribe()
            raise

        return handle

    def next(self, value: T) -> None:
        if self._buffer_size is not None:
            self._buffer.append(value)
            if len(self._buffer) > self._buffer_size:
                self._buffer.pop(0)

        # Snapshot subscribers to prevent mutation issues during iteration
        subscribers_snapshot = list(self._subscribers)
        for subscriber in subscribers_snapshot:
            if subscriber in self._subscribers:
                subscriber(value)

    def error(self, err: Exception) -> None:
        subscribers_snapshot = list(self._subscribers)
        self._subscribers.clear()
        self._buffer.clear()
        for subscriber in subscribers_snapshot:
            try:
                if hasattr(subscriber, 'error'):
                    subscriber.error(err)  # type: ignore
            except Exception:
                pass

    def complete(self) -> None:
        subscribers_snapshot = list(self._subscribers)
        self._subscribers.clear()
        self._buffer.clear()
        for subscriber in subscribers_snapshot:
            try:
                if hasattr(subscriber, 'complete'):
                    subscriber.complete()  # type: ignore
            except Exception:
                pass