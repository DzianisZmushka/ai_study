"""AI wrote a retry helper. It passed a demo and made an outage worse. Fix it.

with_retry must:
- return the result of fn();
- retry only temporary failures: status None (no connection, timeout), 408, 429 and 500 or more;
- make at most `attempts` calls, then raise the last error;
- wait before the next call: 1 s, 2 s, 4 s..., each multiplied by a random number from 0.75 to 1;
- wait at least retry_after when the server has asked for it.
"""
import time
from collections.abc import Callable


class ApiError(Exception):
    def __init__(self, status: int | None, retry_after: float | None = None):
        super().__init__(f"status {status}")
        self.status = status
        self.retry_after = retry_after


def with_retry(fn: Callable, attempts: int = 3, sleep: Callable[[float], None] = time.sleep):
    for _ in range(attempts):
        try:
            return fn()
        except Exception:
            sleep(1)
