"""
Channels and select implementation for Lateralus async runtime.
Handles safe message passing and multiplexing with full support for nullable values (None).
"""

import asyncio
from typing import Any, List, Tuple, Optional, Callable

class ChannelClosedError(Exception):
    """Raised when attempting to send or receive on a closed channel."""
    pass

class _EmptySentinel:
    """Distinct sentinel object to differentiate empty channels from legitimate None values."""
    def __repr__(self) -> str:
        return "<_Empty>"

_EMPTY = _EmptySentinel()

class Channel:
    """Async channel supporting multi-producer, multi-consumer message passing."""
    
    def __init__(self, capacity: int = 0):
        self.capacity = capacity
        self._queue: asyncio.Queue = asyncio.Queue(capacity)
        self._closed = False

    def is_closed(self) -> bool:
        return self._closed

    async def send(self, value: Any) -> None:
        """Send a value into the channel. Can be None."""
        if self._closed:
            raise ChannelClosedError("Cannot send on a closed channel")
        await self._queue.put(value)

    def try_send(self, value: Any) -> bool:
        """Synchronously try to send a value. Returns True if successful."""
        if self._closed:
            raise ChannelClosedError("Cannot send on a closed channel")
        try:
            self._queue.put_nowait(value)
            return True
        except (asyncio.QueueFull, ValueError):
            return False

    async def recv(self) -> Any:
        """Receive a value from the channel. Preserves legitimate None values."""
        if self._queue.empty() and self._closed:
            raise ChannelClosedError("Channel is closed and empty")
        
        value = await self._queue.get()
        return value

    def try_recv(self) -> Tuple[bool, Any]:
        """
        Synchronously try to receive a value.
        Returns a tuple: (success: bool, value: Any).
        Using a separate success boolean ensures a legitimate None value is never dropped or misidentified.
        """
        try:
            value = self._queue.get_nowait()
            return True, value
        except asyncio.QueueEmpty:
            if self._closed:
                raise ChannelClosedError("Channel is closed and empty")
            return False, _EMPTY


async def select(channels: List[Channel]) -> Tuple[int, Any]:
    """
    Selects the first available channel from which a message can be received.
    Returns a tuple of (channel_index, message).
    Legitimate None values are fully preserved and distinguished from empty/closed states.
    """
    if not channels:
        raise ValueError("select() requires at least one channel")

    # Fast path: check for any immediately available messages using try_recv
    while True:
        for idx, chan in enumerate(channels):
            try:
                success, val = chan.try_recv()
                if success:
                    return idx, val
            except ChannelClosedError:
                # If a channel is closed and empty, we can either skip or handle.
                # Standard select behavior skips closed empty channels or checks others.
                pass

        # If none immediately ready, wait for any channel to have data using events/futures or polling.
        # We create futures for receiving from each channel.
        recv_futures = [asyncio.ensure_future(chan.recv()) for chan in channels]
        
        done, pending = await asyncio.wait(
            recv_futures, 
            return_when=asyncio.FIRST_COMPLETED
        )

        # Cancel remaining futures
        for fut in pending:
            fut.cancel()

        for idx, fut in enumerate(recv_futures):
            if fut in done:
                try:
                    val = fut.result()
                    return idx, val
                except ChannelClosedError:
                    # Channel closed during await, continue selecting among remaining
                    continue