from typing import Callable, Optional, Tuple, Union
import time

class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: float):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.request_times = []

    def allow_request(self) -> Tuple[bool, Optional[float]]:
        now = time.time()
        
        # Remove old requests outside the window
        self.request_times = [t for t in self.request_times if now - t <= self.window_seconds]
        
        if len(self.request_times) < self.max_requests:
            self.request_times.append(now)
            return (True, None)
        else:
            # Calculate time until next allowed request
            time_until_available = self.request_times[0] + self.window_seconds - now
            return (False, time_until_available)

    def __call__(self) -> bool:
        return self.allow_request()[0]