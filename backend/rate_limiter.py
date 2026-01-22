import time
import logging
import threading
from collections import deque
from typing import Dict, Deque
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SlidingWindowRateLimiter:
    
    def __init__(self, max_requests: int, window_size_seconds: int = 60):

        self.max_requests = max_requests
        self.window_size = window_size_seconds

        self.requests: Dict[str, Deque[float]] = {}
        self.locks: Dict[str, threading.Lock] = {}
        self.global_lock = threading.Lock()

        logger.info(f"Initialized rate limiter with {max_requests} requests per {window_size_seconds} seconds")

    def _get_lock(self, api_key: str) -> threading.Lock:

        with self.global_lock:
            if api_key not in self.locks:
                self.locks[api_key] = threading.Lock()
                logger.info(f"Created lock for API key: {api_key}")
            return self.locks[api_key]

    def allow_request(self, api_key: str) -> bool:
        now = time.time()
        lock = self._get_lock(api_key)

        with lock:
            if api_key not in self.requests:
                self.requests[api_key] = deque()

            timestamps = self.requests[api_key]

            while timestamps and now - timestamps[0] > self.window_size:
                timestamps.popleft()

            if len(timestamps) < self.max_requests:
                timestamps.append(now)
                logger.info(f"Allowed request for API key: {api_key}")
                return True
            else:
                logger.info(f"Rejected request for API key: {api_key}")
                return False

rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.max_requests_per_minute,
    window_size_seconds=settings.window_size_seconds
)